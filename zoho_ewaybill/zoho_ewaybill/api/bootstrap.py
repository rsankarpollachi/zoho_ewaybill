"""One-time Zoho Self Client auth bootstrap.

Exposes `bootstrap_zoho_auth(authorization_code)` — the canonical entry point
for the user-facing "Zoho Auth Bootstrap" action. The implementation lives in
`zoho_ewaybill.api.oauth.bootstrap_from_authorization_code` so the OAuth
helpers remain grouped together.
"""

from zoho_ewaybill.api.oauth import bootstrap_from_authorization_code


def bootstrap_zoho_auth(authorization_code):
    """Exchange a Self Client authorization code for refresh_token + access_token
    and persist them on Zoho Books Settings.

    This is the canonical, user-facing bootstrap entry point. See
    `zoho_ewaybill.api.oauth.bootstrap_from_authorization_code` for the
    implementation.
    """
    return bootstrap_from_authorization_code(authorization_code)


__all__ = ["bootstrap_zoho_auth"]
