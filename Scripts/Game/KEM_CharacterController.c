//! Combat reload input for the local player (see KEM_CharacterCommandHandler.c).
modded class SCR_CharacterControllerComponent
{
	//------------------------------------------------------------------------------------------------
	override void OnPrepareControls(IEntity owner, ActionManager am, float dt, bool player)
	{
		super.OnPrepareControls(owner, am, dt, player);

		if (player && KEM_Settings.COMBAT_RELOAD_ENABLED)
			am.ActivateContext(KEM_Settings.COMBAT_RELOAD_CONTEXT);
	}

	//------------------------------------------------------------------------------------------------
	protected override void OnControlledByPlayer(IEntity owner, bool controlled)
	{
		super.OnControlledByPlayer(owner, controlled);

		if (!KEM_Settings.COMBAT_RELOAD_ENABLED)
			return;

		InputManager input = GetGame().GetInputManager();
		if (!input)
			return;

		if (controlled && owner == SCR_PlayerController.GetLocalControlledEntity())
			input.AddActionListener(KEM_Settings.COMBAT_RELOAD_ACTION, EActionTrigger.DOWN, KEM_ActionCombatReload);
		else
			input.RemoveActionListener(KEM_Settings.COMBAT_RELOAD_ACTION, EActionTrigger.DOWN, KEM_ActionCombatReload);
	}

	//------------------------------------------------------------------------------------------------
	protected void KEM_ActionCombatReload(float value = 0.0, EActionTrigger trigger = 0)
	{
		CharacterAnimationComponent animation = GetAnimationComponent();
		if (!animation)
			return;

		SCR_CharacterCommandHandlerComponent handler = SCR_CharacterCommandHandlerComponent.Cast(animation.GetCommandHandler());
		if (handler)
			handler.KEM_RequestCombatReload();
	}
}
