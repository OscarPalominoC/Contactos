from django.apps import AppConfig


class RevisionesConfig(AppConfig):
    name = "apps.revisiones"
    verbose_name = "Revisiones y SOAT"

    def ready(self) -> None:
        from apps.revisiones.vencimientos import conectar

        conectar()
