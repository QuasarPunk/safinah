# Archivo histórico de Safinah Desktop 0.2.0

> Solo describe la revisión histórica de Git. Estos comandos, dependencias y recursos gráficos no corresponden al árbol cloud. No ejecutar sobre v0.3.0.

## Uso diario

Abrí `dist\Safinah.exe` con doble clic desde el Explorador. Dejá el ejecutable en esa carpeta. Se abre Inventario en una ventana de Safinah. Cerrá con la X. En el arranque siguiente se vuelve a consultar el mismo SQLite. El perfil de WebView2 es privado y el tema puede reiniciarse. No se crea ningún servicio ni inicio automático.

En una instalación nueva aceptá la inicialización para crear las tablas y las categorías base. No se cargan equipos ficticios. Si hay una revisión anterior reconocida, el diálogo solicita permiso para actualizar. Cerrá primero otros servidores que usen esa base y considerá hacer una copia manual de la base y las fotos. Cancelar termina el arranque. Una revisión desconocida o un fallo impiden abrir el inventario. Nunca se ejecuta un downgrade automático.

## Requisitos y compilación

Windows interactivo, Python 3.13 x64 con su instalación base disponible, .NET Framework compatible con pythonnet y [Microsoft Edge WebView2 Runtime Evergreen](https://developer.microsoft.com/microsoft-edge/webview2/). El runtime se instala manualmente si falta. El lanzador no es autónomo. Requiere el árbol de código, Alembic, recursos y el entorno local. Después de trasladar el proyecto, recreá el entorno virtual si dejó de funcionar.

En PowerShell desde la raíz, para una instalación nueva:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c constraints-win-py313.txt -e ".[desktop,build]"
.\scripts\build_desktop.ps1
```

Si el entorno ya existe, omití el primer comando. El script genera el ICO multirresolución con Pillow a partir del JPEG de marca y usa PyInstaller onefile en modo gráfico. El resultado es `<raíz>\dist\Safinah.exe`. Se empaqueta solo el launcher con el runtime mínimo de PyInstaller y el icono. Los archivos de aplicación y datos se usan desde sus ubicaciones originales. El binario no está firmado. Windows puede solicitar confirmación al ejecutar binarios descargados.

Para crear **opcionalmente** un acceso directo de usuario, ejecutá desde la raíz:

```powershell
.\scripts\create_shortcut.ps1
```

El script no reemplaza accesos existentes. Si cambia la ruta, actualizá el acceso.

## Ciclo de vida

El launcher resuelve la raíz desde su ruta, restablece el directorio de DLL y limpia las variables del empaquetador. Comprueba pythonw y lanza `-E -s -m app.desktop` sin shell ni consola. El launcher termina y la ventana pertenece a pythonw. Un mutex de Windows identificado por el directorio resuelto de la base impide varias ventanas sobre esa carpeta. Windows libera el identificador al terminar el proceso.

El proceso verifica WebView2, permisos, revisión Alembic, tablas y columnas. Reserva un socket en 127.0.0.1 con puerto dinámico. Uvicorn corre en un hilo del mismo proceso sin recarga ni access log. Se exige que /api/health devuelva el identificador aleatorio del arranque en 15 segundos. pywebview usa EdgeChromium en el hilo principal, sin API nativa propia, y limita la navegación a ese origen. La X solicita el cierre ordenado de Uvicorn, con 8 segundos de gracia y hasta 12 segundos de espera del hilo. Si se agota la espera se avisa y se termina el propio proceso. Revisá la última operación en ese caso.

## Diagnóstico

- **Ya está abierto**. Buscá la ventana existente. El mutex no bloquea un servidor independiente iniciado manualmente.
- **No se encuentra el proyecto**. Comprobá la ubicación del EXE, la instalación base de Python y .venv. Reinstalá los grupos indicados si faltan módulos.
- **WebView2**. Instalá o repará Evergreen y verificá .NET. No se instala software del sistema en segundo plano.
- **Configuración o esquema inválido**. Revisá .env, permisos de escritura y la revisión con Alembic. Conservá los datos si falla una actualización. No borres la base ni marques una revisión manualmente.
- **Servidor no disponible**. Revisá las restricciones de loopback y los permisos del sistema. No hace falta liberar el puerto 8000.
- **Uso como servidor**. Consultá el README. Swagger y ReDoc quedan reservados al modo servidor.

## Verificación opcional

Con los grupos desktop, build, test y ui, Edge instalado y el EXE compilado, ejecutá `python -m scripts.smoke_web` y `python -m scripts.smoke_desktop` desde el entorno. El segundo abre ventanas reales, habilita depuración local temporal para Playwright en el proceso de prueba, usa Get-NetTCPConnection y simula una interrupción del proceso de prueba. Usá una sesión interactiva sin otras aperturas simultáneas de Safinah. Ambos recorridos usan datos sintéticos temporales. El cierre forzado puede dejar archivos temporales del runtime.
