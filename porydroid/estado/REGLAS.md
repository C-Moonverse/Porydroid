# Reglas de Gerente-Z (para la fusión futura)

1. Un plugin vive en `plugins/<id>/` con `plugin.json` (id, name, version X.Y.Z, entry, requires, provides) y su punto de entrada.
2. Los paquetes son `.zip` con una única carpeta raíz `<id>/`. Se rechazan rutas absolutas, `..`, enlaces simbólicos,
   más de 5000 archivos, más de 200 MB descomprimidos y ratios de compresión sospechosos.
3. `requires` mapea id → restricción de versión (`>=1.0.0`, `<2`, `==`, `!=`, `^1.2`, varias separadas por coma).
   La clave `porydroid` se compara con la versión de la app; las demás son plugins.
4. Un plugin nunca se activa (ni el host lo carga) con una dependencia ausente, inactiva o de versión incompatible.
5. Instalar es atómico: se extrae a un temporal, se verifica y se cambia de nombre. Si falla, queda lo que había.
6. Desinstalar borra solo `plugins/<id>/` y su entrada del registro; la base no se toca.
   Si otros plugins dependen de él hay que pedir cascada.
7. `gerente` es del sistema: no se instala, desinstala ni desactiva por API.
8. `estado/registro.json` es la fuente del estado (activo/inactivo y selección del checklist); `estado/CHANGELOG.md` solo se añade.
