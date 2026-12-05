# El mensaje en vídeo del Yeti — Writeup CTF

🇬🇧 [Read in English](README.md)

| | |
|---|---|
| **Categoría** | Forense / Esteganografía / Reversing |
| **Alcance** | Un único fichero MP4 (sin máquina objetivo) |
| **Formato de bandera** | `ABC-DEFGH` (no `THM{...}`) |
| **Técnicas** | Análisis de átomos MP4, ficheros políglotas, reparación de cabecera ELF, resolución de Sokoban con BFS |

> ⚠️ La bandera está censurada para respetar las normas de la plataforma. Sigue los pasos para obtenerla tú.

## Resumen

El vídeo se reproduce con normalidad, pero después de los datos multimedia (`mdat`) hay un átomo `free` de 7 KB. Dentro hay un acertijo, una cabecera ELF de 64 bytes escrita en hex y código x86-64. Si pones esa cabecera encima de los primeros 64 bytes del vídeo, el fichero pasa a ser un ejecutable Linux: un Sokoban en terminal. Al resolverlo, las posiciones finales de las cajas forman la bandera.

---

## 1. Análisis superficial (sin resultados)

```bash
ffprobe -hide_banner challenge.mp4
exiftool challenge.mp4
```

- 46 s, H.264 1920x1080 a 25 fps, audio AAC estéreo
- `encoder: Lavf62.12.102` (generado con FFmpeg)

También saqué un fotograma cada 3 segundos y les subí el contraste para revisar el fondo oscuro. Además generé un espectrograma del audio. Lo único que apareció fue la animación de un Yeti hablando y voz normal.

```bash
ffmpeg -i challenge.mp4 -vf fps=1/3,scale=640:-1 frames/%02d.png
ffmpeg -i challenge.mp4 -lavfi showspectrumpic=s=1600x800 spectrogram.png
```

**Conclusión:** ffprobe y exiftool solo informan de lo que necesita un reproductor. Ninguno busca datos guardados fuera de las pistas.

## 2. Recorrer la estructura de átomos del MP4 (el paso clave)

Un MP4 es una secuencia de **átomos** (*boxes*). Cada átomo empieza con 4 bytes de tamaño (big-endian) y 4 bytes de tipo. [`scripts/mp4_atoms.py`](scripts/mp4_atoms.py) los lista:

```text
    offset  type          size
         0  ftyp            32   ← tipo de fichero (normal)
        32  moov         36417   ← índice / metadatos (normal)
     36449  free             8   ← relleno de FFmpeg (normal)
     36457  mdat       9809438   ← datos de audio/vídeo (normal)
   9845895  free          7487   ← ⚠️ SOSPECHOSO
```

**Por qué llama la atención:** los reproductores se saltan los átomos `free`, así que son un escondite ideal. Uno de 8 bytes es relleno corriente. Un **`free` de 7.487 bytes colocado después de `mdat`** no es algo que genere FFmpeg, y además el vídeo se sigue reproduciendo sin problemas.

## 3. Extraer el payload oculto

```bash
python3 scripts/extract_tail.py challenge.mp4 tail.bin
strings -n 4 tail.bin | head -40
```

El payload contiene:

1. **Un acertijo:**
   > *A video I leave for the fools who ascend,*
   > *but films become fangs when the first bytes you bend.*
   > *Strike the head from the reel, sixty-four runes overwrite,*
   > *and the elf beneath wakes to greet you tonight.*
2. **Una cadena hex** que empieza por `7f454c46`, es decir `\x7fELF`, el *magic number* de los ejecutables Linux.
3. **Código máquina x86-64.** Se reconoce por fragmentos de prólogos de funciones como `AWAVI` y por los opcodes de `syscall` (`0f 05`).

**Cómo interpretar el acertijo:** "strike the head" significa sustituir la cabecera del fichero. "Sixty-four runes overwrite" significa sobrescribir **64 bytes**, el tamaño de una cabecera ELF64. "The elf beneath wakes" significa que el fichero se convierte en un binario **ELF**.

## 4. Reconstruir el ejecutable (fichero políglota)

```bash
python3 scripts/patch_elf.py challenge.mp4 yeti.elf
file yeti.elf
readelf -h -l yeti.elf
```

```text
yeti.elf: ELF 64-bit LSB executable, x86-64, statically linked, no section header
LOAD  Offset 0x0  VirtAddr 0x400000  FileSiz 0x9659c6 (= el fichero entero)  Flags R E
Entry point 0xd63e16  → offset 0x963e16 en el fichero (dentro del átomo 'free' oculto)
```

Un único segmento `PT_LOAD` carga el **fichero completo** en memoria, y el punto de entrada cae en el código escondido en el átomo final. Los datos del vídeo simplemente se cargan junto con él.

## 5. Ejecutarlo: un Sokoban

> 🧪 Ejecuta binarios desconocidos solo dentro de una VM o un contenedor aislado.

```bash
chmod +x yeti.elf && ./yeti.elf
```

```text
            BCD FGHIJ          ← casillas con letras
     ..B.C#D##A.               ← cajas A B C D
            @                  ← jugador

To get the flag, push crates A B C D onto letter tiles.
Their final positions must ascend from left to right.
```

Mapa transcrito de la salida ANSI (`#` pared, `T` casilla, `@` jugador):

```text
##TTT#TTTTT#
#..#......##
#.B.C#D##A.#
#.#........#
#...#@.#####
```

## 6. Resolver el puzzle con BFS

[`scripts/solve_sokoban.py`](scripts/solve_sokoban.py) hace una búsqueda en anchura sobre (posición del jugador, posiciones de las cajas). Se detiene cuando las cuatro cajas están en la fila de casillas en el orden A < B < C < D.

```text
states explored: 14567280
crate columns A-D: (38, 40, 43, 44)  moves: 127
```

Solo hay **una** colocación final válida, así que la bandera es única.

## 7. Introducir la solución en el juego

El juego lee pulsaciones directamente de una TTY, así que [`scripts/play.py`](scripts/play.py) lo controla mediante un pseudo-terminal y muestra la pantalla final con `pyte`.

```bash
pip install pyte
python3 scripts/play.py ./yeti.elf <movimientos-del-paso-6>
```

Cuando resuelves el puzzle, las paredes del mapa desaparecen. Lee la fila de casillas de izquierda a derecha, poniendo la letra de cada caja en lugar de la casilla que ocupa. Así sale la bandera en formato `ABC-DEFGH`:

```text
Bandera: XXX-XXXXX   (censurada)
```

Ojo: si mandas las teclas más rápido que el bucle de redibujado del juego, se pierden movimientos. Con unos 120 ms por tecla funciona bien.

---

## Lecciones para blue team / SOC

- **Busca datos después del final lógico de un fichero:** tras `mdat` en MP4, tras `FFD9` en JPEG, tras `IEND` en PNG, o antes del directorio central en ZIP. Comparar el tamaño real del fichero con el que debería tener según su formato es una forma rápida de encontrar payloads ocultos.
- **Los ficheros políglotas** son válidos en dos formatos a la vez. Basta cambiar la cabecera para que un vídeo de apariencia inofensiva se convierta en un ejecutable. El malware real usa este truco para colar payloads por filtros que solo miran la extensión o el tipo MIME.
- **Herramientas útiles:** `binwalk`, `xxd`/`tail -c`, `strings`, `mp4dump` (Bento4), `MP4Box -info` (GPAC), `readelf` y reglas YARA que detecten `\x7fELF` en offsets distintos de cero.

## Estructura del repositorio

```text
.
├── README.md            # writeup en inglés
├── README.es.md         # esta versión en español
└── scripts/
    ├── mp4_atoms.py     # lista los átomos del MP4
    ├── extract_tail.py  # extrae el átomo final oculto
    ├── patch_elf.py     # sobrescribe los primeros 64 bytes con la cabecera ELF
    ├── solve_sokoban.py # solver BFS
    └── play.py          # controla el juego por PTY y muestra el resultado
```

*Writeup de **astra**.*
