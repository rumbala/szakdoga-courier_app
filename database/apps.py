import os

from django.apps import AppConfig

import threading

from django.apps import AppConfig



class DatabaseConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'database'
    def ready(self):

        if os.environ.get("RUN_MAIN") != "true":
            return

        from .service.TEST_order_generator_service import OrderMonitoringService

        threading.Thread(
            target=OrderMonitoringService.run_forever,
            daemon=True,
            name="OrderMonitoring",
        ).start()

        print("[MONITOR] Háttérszál elindítva.")