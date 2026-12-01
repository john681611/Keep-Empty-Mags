//! Tuning values for Keep Empty Mags. Change them here only.
class KEM_Settings
{
	//! How long to watch a reload before giving up. MG box reloads take about 8 s.
	static const float PICKUP_TIMEOUT_S = 20;

	//! Internal feature flag: the combat reload (double tap reload) drops the magazine, empty or not.
	static const bool COMBAT_RELOAD_ENABLED = true;

	//! Input action and context for the combat reload, defined in Configs/System/chimeraInputCommon.conf.
	static const string COMBAT_RELOAD_ACTION = "KEM_CombatReload";
	static const string COMBAT_RELOAD_CONTEXT = "KEM_CombatReloadContext";
}
