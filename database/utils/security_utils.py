class SecurityUtilService:
    @staticmethod
    def mask_email(email: str) -> str:
        try:
            email_name, domain = email.split("@")
            if len(email_name) > 2:
                masked_name = email_name[0] + "*" * (len(email_name) - 2) + email_name[-1]
            else:
                masked_name = email_name[0] + "*"
            return f"{masked_name}@{domain}"
        except ValueError:
            return "***@***.***"

    @staticmethod
    def mask_phone(phone_number) -> str:
        phone_str = str(phone_number)
        return f"{'*' * (len(phone_str) - 3)}{phone_str[-3:]}"  