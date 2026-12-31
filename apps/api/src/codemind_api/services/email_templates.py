"""Branded HTML and plain-text transactional email templates for CODEMIND AI."""

from __future__ import annotations

import html
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RenderedEmailTemplate:
    """Subject plus synchronized HTML and plain-text MIME bodies."""

    subject: str
    html_body: str
    text_body: str


def _wrap_html(
    *,
    heading: str,
    body_html: str,
    cta_label: str | None,
    cta_url: str | None,
    footnote: str,
) -> str:
    safe_heading = html.escape(heading)
    safe_footnote = html.escape(footnote)
    cta_block = ""
    if cta_label and cta_url:
        safe_label = html.escape(cta_label)
        safe_url = html.escape(cta_url, quote=True)
        cta_block = (
            f'<p style="margin:24px 0;">'
            f'<a href="{safe_url}" '
            f'style="display:inline-block;background-color:#EFC575;color:#201A0D;'
            f'text-decoration:none;font-weight:600;font-size:14px;padding:12px 22px;'
            f'border-radius:7px;">{safe_label}</a></p>'
            f'<p style="margin:0 0 12px 0;font-size:12px;color:#525866;word-break:break-all;">'
            f'Fallback link: <a href="{safe_url}" style="color:#8E651C;">{safe_url}</a></p>'
        )

    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8" />'
        '<meta name="viewport" content="width=device-width,initial-scale=1" />'
        f"<title>{safe_heading}</title></head>"
        '<body style="margin:0;padding:24px;background-color:#F4F4F6;'
        "font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;"
        'color:#141518;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="max-width:580px;margin:0 auto;background-color:#FFFFFF;'
        'border:1px solid #DCDFE4;border-radius:10px;overflow:hidden;">'
        '<tr><td style="background-color:#070708;padding:20px 28px;'
        'border-bottom:2px solid #EFC575;">'
        '<span style="font-size:15px;font-weight:700;letter-spacing:0.06em;color:#F5F4EF;">'
        'CODEMIND <span style="color:#EFC575;">AI</span></span>'
        '<div style="font-size:11px;color:#B0B3BC;margin-top:4px;">'
        "Understand. Analyze. Visualize. Secure. Modernize.</div>"
        "</td></tr>"
        '<tr><td style="padding:28px;">'
        '<h1 style="margin:0 0 14px 0;font-size:20px;line-height:1.3;color:#141518;">'
        f"{safe_heading}</h1>"
        f"{body_html}"
        f"{cta_block}"
        '<hr style="border:none;border-top:1px solid #E5E7EB;margin:24px 0 16px 0;" />'
        f'<p style="margin:0;font-size:12px;line-height:1.5;color:#5F6368;">{safe_footnote}</p>'
        "</td></tr></table></body></html>"
    )


def render_verification_email(
    *,
    recipient_name: str,
    verify_url: str,
    expires_hours: int = 24,
) -> RenderedEmailTemplate:
    """Render account email verification message."""
    safe_name = html.escape(recipient_name or "Engineer")
    subject = "Verify your CODEMIND AI email address"
    body_html = (
        f'<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">Hello {safe_name},</p>'
        '<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">'
        "Welcome to CODEMIND AI. Confirm your email address to complete account setup. "
        f"This single-use link expires in <strong>{expires_hours} hours</strong>.</p>"
    )
    footnote = (
        "If you did not create a CODEMIND AI account, you can safely ignore this message."
    )
    text_body = (
        f"Hello {recipient_name or 'Engineer'},\n\n"
        "Confirm your CODEMIND AI email address using the single-use link below:\n"
        f"{verify_url}\n\n"
        f"This link expires in {expires_hours} hours.\n"
        f"{footnote}\n"
    )
    return RenderedEmailTemplate(
        subject=subject,
        html_body=_wrap_html(
            heading="Verify your email address",
            body_html=body_html,
            cta_label="Verify email address",
            cta_url=verify_url,
            footnote=footnote,
        ),
        text_body=text_body,
    )


def render_password_reset_email(
    *,
    recipient_name: str,
    reset_url: str,
    expires_hours: int = 1,
) -> RenderedEmailTemplate:
    """Render password recovery message."""
    safe_name = html.escape(recipient_name or "Engineer")
    subject = "Reset your CODEMIND AI password"
    body_html = (
        f'<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">Hello {safe_name},</p>'
        '<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">'
        "A password reset was requested for your account. Use the button below to choose "
        f"a new password. This single-use link expires in <strong>{expires_hours} hour(s)</strong>."
        "</p>"
    )
    footnote = (
        "If you did not request a password reset, no changes were made to your account."
    )
    text_body = (
        f"Hello {recipient_name or 'Engineer'},\n\n"
        "Reset your CODEMIND AI password using the single-use link below:\n"
        f"{reset_url}\n\n"
        f"This link expires in {expires_hours} hour(s).\n"
        f"{footnote}\n"
    )
    return RenderedEmailTemplate(
        subject=subject,
        html_body=_wrap_html(
            heading="Reset your password",
            body_html=body_html,
            cta_label="Reset password",
            cta_url=reset_url,
            footnote=footnote,
        ),
        text_body=text_body,
    )


def render_workspace_invitation_email(
    *,
    recipient_name: str,
    workspace_name: str,
    role_label: str,
    inviter_name: str,
    workspace_url: str,
) -> RenderedEmailTemplate:
    """Render workspace membership invitation/addition notice."""
    safe_name = html.escape(recipient_name or "Engineer")
    safe_ws = html.escape(workspace_name)
    safe_role = html.escape(role_label)
    safe_inviter = html.escape(inviter_name)
    subject = f"You were added to {workspace_name} on CODEMIND AI"
    body_html = (
        f'<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">Hello {safe_name},</p>'
        '<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">'
        f"<strong>{safe_inviter}</strong> granted you <strong>{safe_role}</strong> access to "
        f"the workspace <strong>{safe_ws}</strong> on CODEMIND AI.</p>"
    )
    footnote = (
        "Workspace repositories remain private and isolated under role-based access control."
    )
    text_body = (
        f"Hello {recipient_name or 'Engineer'},\n\n"
        f"{inviter_name} granted you {role_label} access to workspace '{workspace_name}'.\n"
        f"Open workspace: {workspace_url}\n\n"
        f"{footnote}\n"
    )
    return RenderedEmailTemplate(
        subject=subject,
        html_body=_wrap_html(
            heading=f"Workspace access: {workspace_name}",
            body_html=body_html,
            cta_label="Open workspace",
            cta_url=workspace_url,
            footnote=footnote,
        ),
        text_body=text_body,
    )


def render_password_changed_email(
    *,
    recipient_name: str,
    login_url: str,
) -> RenderedEmailTemplate:
    """Render account security notification after a password reset."""
    safe_name = html.escape(recipient_name or "Engineer")
    subject = "Your CODEMIND AI password was changed"
    body_html = (
        f'<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">Hello {safe_name},</p>'
        '<p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;">'
        "Your CODEMIND AI password was reset successfully and all previous active sessions "
        "were revoked for your protection.</p>"
    )
    footnote = (
        "If you did not perform this change, contact your workspace administrator immediately."
    )
    text_body = (
        f"Hello {recipient_name or 'Engineer'},\n\n"
        "Your CODEMIND AI password was changed and previous sessions were revoked.\n"
        f"Sign in: {login_url}\n\n"
        f"{footnote}\n"
    )
    return RenderedEmailTemplate(
        subject=subject,
        html_body=_wrap_html(
            heading="Password updated",
            body_html=body_html,
            cta_label="Sign in",
            cta_url=login_url,
            footnote=footnote,
        ),
        text_body=text_body,
    )
