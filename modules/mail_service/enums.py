from enum import Enum


class EmailStatus(str, Enum):
    SENT = "sent"
    FAILED = "failed"
    SCHEDULED = "scheduled"


class EmailCategory(str, Enum):
    TRANSACTIONAL = "transactional"
    MARKETING = "marketing"
    SYSTEM = "system"


class EmailTemplate(str, Enum):
    USER_WELCOME = "transactional/user_welcome"
    PASSWORD_RESET = "transactional/password_reset"
    LEAD_NOTIFICATION = "transactional/lead_notification"
    PROMO = "marketing/promo"
    NEWSLETTER = "marketing/newsletter"
    ERROR_REPORT = "system/error_report"


class ProviderName(str, Enum):
    SMTP = "smtp"
    SENDGRID = "sendgrid"
    YANDEX = "yandex_360"
    MAILGUN = "mailgun"


TEMPLATE_CATEGORY_MAP: dict[EmailTemplate, EmailCategory] = {
    EmailTemplate.USER_WELCOME: EmailCategory.TRANSACTIONAL,
    EmailTemplate.PASSWORD_RESET: EmailCategory.TRANSACTIONAL,
    EmailTemplate.LEAD_NOTIFICATION: EmailCategory.TRANSACTIONAL,
    EmailTemplate.PROMO: EmailCategory.MARKETING,
    EmailTemplate.NEWSLETTER: EmailCategory.MARKETING,
    EmailTemplate.ERROR_REPORT: EmailCategory.SYSTEM,
}


TEMPLATE_SUBJECTS: dict[EmailTemplate, str] = {
    EmailTemplate.USER_WELCOME: "Welcome to Mail Service",
    EmailTemplate.PASSWORD_RESET: "Reset Your Password",
    EmailTemplate.LEAD_NOTIFICATION: "New Lead Notification",
    EmailTemplate.PROMO: "Exclusive Promotion Inside",
    EmailTemplate.NEWSLETTER: "Latest Newsletter Update",
    EmailTemplate.ERROR_REPORT: "System Error Report",
}


