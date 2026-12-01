//! Keeps the magazine after the local player's reload, and drops it after a combat reload.
//! The vanilla reload always runs unchanged. This only watches it and tidies up when it ends
//! (see docs/sdlc/spec.md section 8 for why).
modded class SCR_CharacterCommandHandlerComponent
{
	//! Reload type the engine uses for "Detach magazine". It is not a reload, so it is not watched.
	protected static const int KEM_RELOAD_TYPE_DETACH = 6;
	protected static const int KEM_POLL_MS = 100;
	//! The reload may not report IsReloading() on its first frames.
	protected static const float KEM_START_GRACE_S = 0.5;
	//! How long a combat reload request waits for its reload to start.
	protected static const int KEM_COMBAT_REQUEST_MS = 1000;

	protected IEntity m_KEM_WatchedMagazine;
	protected bool m_bKEM_Watching;
	protected bool m_bKEM_Combat;
	protected bool m_bKEM_CombatRequested;
	protected float m_fKEM_WatchedTime;

	//------------------------------------------------------------------------------------------------
	override bool HandleWeaponReloading(CharacterInputContext pInputCtx, float pDt, int pCurrentCommandID)
	{
		if (!m_bKEM_Watching && pInputCtx.WeaponIsStartReloading() && pInputCtx.GetWeaponReloadType() != KEM_RELOAD_TYPE_DETACH && KEM_IsLocalPlayer())
			KEM_StartWatch();

		return HandleWeaponReloadingDefault(pInputCtx, pDt, pCurrentCommandID);
	}

	//------------------------------------------------------------------------------------------------
	//! Combat reload: the magazine is dropped when the reload ends, empty or not.
	//! Marks the reload that is running, or starts one.
	void KEM_RequestCombatReload()
	{
		if (!KEM_Settings.COMBAT_RELOAD_ENABLED || !KEM_IsLocalPlayer())
			return;

		if (m_bKEM_Watching)
		{
			m_bKEM_Combat = true;
			return;
		}

		if (!m_CharacterControllerComp || !m_CharacterControllerComp.ReloadWeapon())
			return;

		m_bKEM_CombatRequested = true;
		GetGame().GetCallqueue().Remove(KEM_ClearCombatRequest);
		GetGame().GetCallqueue().CallLater(KEM_ClearCombatRequest, KEM_COMBAT_REQUEST_MS, false);
	}

	//------------------------------------------------------------------------------------------------
	protected void KEM_ClearCombatRequest()
	{
		m_bKEM_CombatRequested = false;
	}

	//------------------------------------------------------------------------------------------------
	protected void KEM_StartWatch()
	{
		bool combat = m_bKEM_CombatRequested;
		m_bKEM_CombatRequested = false;

		IEntity magazine = KEM_GetWeaponMagazine();
		if (!magazine)
			return;

		m_KEM_WatchedMagazine = magazine;
		m_bKEM_Combat = combat;
		m_fKEM_WatchedTime = 0;
		m_bKEM_Watching = true;
		GetGame().GetCallqueue().CallLater(KEM_PollWatch, KEM_POLL_MS, false);
	}

	//------------------------------------------------------------------------------------------------
	protected void KEM_StopWatch()
	{
		m_bKEM_Watching = false;
		m_bKEM_Combat = false;
		m_KEM_WatchedMagazine = null;
	}

	//------------------------------------------------------------------------------------------------
	protected void KEM_PollWatch()
	{
		if (!m_bKEM_Watching)
			return;

		m_fKEM_WatchedTime += KEM_POLL_MS * 0.001;
		if (!m_KEM_WatchedMagazine || !m_CharacterControllerComp || m_fKEM_WatchedTime > KEM_Settings.PICKUP_TIMEOUT_S
			|| m_CharacterControllerComp.GetLifeState() != ECharacterLifeState.ALIVE)
		{
			KEM_StopWatch();
			return;
		}

		bool inWeapon = KEM_IsInWeapon(m_KEM_WatchedMagazine);
		if (m_CharacterControllerComp.IsReloading() || (inWeapon && m_fKEM_WatchedTime < KEM_START_GRACE_S))
		{
			GetGame().GetCallqueue().CallLater(KEM_PollWatch, KEM_POLL_MS, false);
			return;
		}

		// Reload cancelled, or the magazine is still in a weapon after a weapon switch: leave it alone.
		if (inWeapon)
		{
			KEM_StopWatch();
			return;
		}

		SCR_InventoryStorageManagerComponent inventory = KEM_GetInventory();
		if (inventory)
		{
			IEntity root = m_KEM_WatchedMagazine.GetRootParent();
			if (root == m_KEM_WatchedMagazine && !m_bKEM_Combat)
				inventory.TryInsertItem(m_KEM_WatchedMagazine, EStoragePurpose.PURPOSE_DEPOSIT);
			else if (root == m_KEM_WatchedMagazine && m_bKEM_Combat)
				KEM_NotifyDropped(m_KEM_WatchedMagazine);
			else if (root == m_OwnerEntity && m_bKEM_Combat && inventory.TryRemoveItemFromInventory(m_KEM_WatchedMagazine))
				KEM_NotifyDropped(m_KEM_WatchedMagazine);
		}

		KEM_StopWatch();
	}

	//------------------------------------------------------------------------------------------------
	//! Local "<magazine> dropped (empty|partial|full)" notification after a combat reload.
	protected void KEM_NotifyDropped(notnull IEntity magazine)
	{
		RplComponent replication = RplComponent.Cast(magazine.FindComponent(RplComponent));
		BaseMagazineComponent ammo = BaseMagazineComponent.Cast(magazine.FindComponent(BaseMagazineComponent));
		if (!replication || !ammo)
			return;

		ENotification notification = ENotification.KEM_MAGAZINE_DROPPED_PARTIAL;
		if (ammo.GetAmmoCount() == 0)
			notification = ENotification.KEM_MAGAZINE_DROPPED_EMPTY;
		else if (ammo.GetAmmoCount() >= ammo.GetMaxAmmoCount())
			notification = ENotification.KEM_MAGAZINE_DROPPED_FULL;

		SCR_NotificationsComponent.SendLocal(notification, replication.Id());
	}

	//------------------------------------------------------------------------------------------------
	protected bool KEM_IsLocalPlayer()
	{
		if (!m_OwnerEntity)
			return false;

		return SCR_PlayerController.GetLocalControlledEntity() == m_OwnerEntity;
	}

	//------------------------------------------------------------------------------------------------
	protected IEntity KEM_GetWeaponMagazine()
	{
		if (!m_WeaponManager)
			return null;

		BaseWeaponComponent weapon = m_WeaponManager.GetCurrentWeapon();
		if (!weapon)
			return null;

		BaseMagazineComponent magazine = weapon.GetCurrentMagazine();
		if (!magazine)
			return null;

		return magazine.GetOwner();
	}

	//------------------------------------------------------------------------------------------------
	protected SCR_InventoryStorageManagerComponent KEM_GetInventory()
	{
		if (!m_OwnerEntity)
			return null;

		return SCR_InventoryStorageManagerComponent.Cast(m_OwnerEntity.FindComponent(SCR_InventoryStorageManagerComponent));
	}

	//------------------------------------------------------------------------------------------------
	protected bool KEM_IsInWeapon(notnull IEntity magazine)
	{
		InventoryItemComponent item = InventoryItemComponent.Cast(magazine.FindComponent(InventoryItemComponent));
		if (!item)
			return false;

		InventoryStorageSlot slot = item.GetParentSlot();
		if (!slot)
			return false;

		return WeaponAttachmentsStorageComponent.Cast(slot.GetStorage()) != null;
	}
}
