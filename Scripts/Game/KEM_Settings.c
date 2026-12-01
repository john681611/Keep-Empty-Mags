//! Tuning values for Keep Empty Mags. Change them here only.
class KEM_Settings
{
	//! Extra time a keep reload takes compared with vanilla, from the first reload press.
	static const float EXTRA_RELOAD_TIME_S = 1.0;

	//! How long a keep reload waits for a second tap before it detaches the magazine.
	//! Must not be shorter than the double click time of the fast reload input.
	static const float DOUBLE_TAP_WINDOW_S = 0.3;

	//! Fallback design only: how long reload must be held to start a keep reload.
	static const float KEEP_HOLD_TIME_S = 0.5;
}
