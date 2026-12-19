# Gerente-Z (instancia de Gerente-Z)
Responsable de: instalación, desinstalación, activación, dependencias y registro de plugins.
Estado de partida:
- core/plugins/host.py ya descubre plugins por manifiesto (plugin.json + plugin.py).
- gerente_orquestador_legacy.py es el orquestador antiguo: importa analyst y ranker directamente.
  FALLA hoy con "No module named core.ranker" y hace que /api/analyze no devuelva veredicto.
  Debe reescribirse para usar host.module() y no importar plugins por nombre.
Pendiente de diseño: instalación desde paquetes comprimidos dentro de la app (checklist de instalación).
