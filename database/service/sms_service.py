class SMSService:

    @staticmethod
    def send_sms(phone_number, message):
        print("----- SMS -----")
        print(f"Címzett: {phone_number}")
        print(f"Üzenet: {message}")
        print("----------------")