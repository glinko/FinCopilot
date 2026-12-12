/** Same-window invalidation/revalidation hints; never carry identity or credentials. */
export const SESSION_VERIFIED = "fincopilot-session-verified";
export const SESSION_INVALID = "fincopilot-session-invalid";
/** Request a new bounded server check; the event itself never verifies access. */
export const SESSION_RECHECK = "fincopilot-session-recheck";
