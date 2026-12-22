# Compilación Blender Pencil (rama `ipad-pencil-controls`)

IPA sin firma para iPad físico (arm64, iPadOS 16 o posterior), a partir de -=S=- / Blender 5.3.

## Controles en modo Pencil (interfaz Touch)

| Gesto | Acción |
|---|---|
| Arrastrar un dedo | Rotar la vista |
| Arrastrar dos dedos / pellizcar | Desplazar / zoom |
| Toque de dos / tres dedos | Deshacer / rehacer |
| Toque con el Pencil | Seleccionar; con **Multi-Select** activo, agregar o quitar |
| Mantener quieto el Pencil (Objeto, Edición, Pose) | Menú contextual (clic derecho) |
| Deslizar tres dedos hacia abajo con una herramienta activa | Cancelar (ESC), incluido Knife |
| Botones **Cancel** / **Confirm** | Cancelar / confirmar la herramienta activa |

## Correcciones del 2026-12-22

- `GHOST_WindowIOS::scalePointToWindow` recibe `const CGPoint &`: solo lee el punto y UIKit le
  pasa temporales. Era el error que detenía la compilación.
- El deslizamiento de tres dedos ahora también cancela Knife; antes solo lo hacía el botón.
- `Info.plist` usa `$(PRODUCT_BUNDLE_IDENTIFIER)`. Tenía un identificador fijo e ignoraba el que
  se pasa a `xcodebuild`. Tras cambiar ese archivo hay que volver a ejecutar `cmake`.
- `APPLE_IOS_CPU` pasa de `apple-m5` a `apple-m1`. Con M5, la app se cerraba al abrir en un iPad
  M1 (`SIGILL` por la instrucción `SMAX`). Si ya existe una carpeta de compilación, hay que
  pasar `-DAPPLE_IOS_CPU=apple-m1` a `cmake`, porque el valor anterior queda en su caché.
- El botón de modo (mano / lápiz) de la fila superior cambia con el dedo o con el Pencil. Antes un
  dedo podía salir del modo Pencil pero no volver.
- Los archivos nuevos muestran las flechas de mover sobre lo seleccionado, con cualquier
  herramienta. Rotar y escalar se activan en Viewport Gizmos.
- Los toques caen donde se dibuja también con la pantalla del iPad en "Más espacio". La escala se
  mide del drawable; antes se usaba la de la pantalla y todo quedaba un 16 % corrido.
- Un dedo rota la vista también mientras corre mover, rotar, escalar o extruir (modo Pencil). El
  valor no cambia. En Bevel, Inset y Loop Cut un dedo sigue sin hacer nada.
- Los kernels de Cycles se precompilan solo si una escena usa Cycles. Antes se hacía siempre y
  dejaba al visor de EEVEE esperando al compilador de Metal; si se salía de la app, iPadOS la cerraba.
- Mantener presionado el Pencil después de cerrar una ventana (Preferencias, un render) ya no cierra
  la app.

## Compilar

Los pasos están en `.github/workflows/build-ipad-pencil.yml`. En local, `-parallelizeTargets -jobs 7`
(M4, 16 GB) terminó la compilación completa en unos 16 minutos; `git lfs install --local` también
hace falta dentro de `lib/macos_arm64` antes de `git lfs pull`.

## Comprobar

```bash
python3 tools/sharit/checks/check_pencil_gestures.py
```

Consulta la tabla real de gestos sin compilar Blender. No simula toques: eso lo hace el banco de
pruebas (`tools/sharit/bench`), que necesita una compilación con `WITH_SHARIT_BENCH=ON` y no se ha
ejecutado sobre esta versión.
