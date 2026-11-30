"""Arma los sonidos de la portada 3D desde la biblioteca local de efectos (todos CC0, Freesound via Openverse).

    python docs/portada-3d/sonidos.py

Recorta cada uno, le pone una entrada y salida suaves, lo deja en mono y con el pico a -3 dB,
y lo guarda como mp3 en assets/audio/portada-3d/. Solo se descargan si alguien aprieta
"Activar sonido" en la portada. Los puntos donde suena cada uno estan en assets/js/portada-3d.js.

Origen de cada sonido (biblioteca local: ~/Proyectos GoGoDevS/sfx-biblioteca/openverse, o la carpeta
que diga la variable de entorno SFX_BIBLIOTECA):
  error    ui/user_interface_beep_error_404_glitch   VeinAdams      freesound.org/people/VeinAdams/sounds/713179
  quiebre  glitch/glitch_01                          JacksonMiller0 freesound.org/people/JacksonMiller0/sounds/237607
  escaner  whoosh/deep_whoosh_1                      (ver creditos.csv de la biblioteca)
  listo    ui/success_1                              Leszek_Szary   freesound.org/people/Leszek_Szary/sounds/171671
  toque    click/soft_ui_button_click                Jummit         freesound.org/people/Jummit/sounds/528561
  mensaje  pop/bubble_pop                            Mafon2         freesound.org/people/Mafon2/sounds/253956
"""
import os
import re
import subprocess
from pathlib import Path

BIBLIOTECA = Path(os.environ.get('SFX_BIBLIOTECA') or Path.home() / 'Proyectos GoGoDevS' / 'sfx-biblioteca' / 'openverse')
DESTINO = Path(__file__).resolve().parent.parent.parent / 'assets' / 'audio' / 'portada-3d'
# nombre: (archivo, desde, hasta, entrada, salida)   tiempos en segundos
SONIDOS = {
    'error': ('ui/user_interface_beep_error_404_glitch_59b5c944.mp3', 0.05, 0.62, 0.005, 0.08),
    'quiebre': ('glitch/glitch_01_52980dee.mp3', 0.04, 0.39, 0.004, 0.06),
    'escaner': ('whoosh/deep_whoosh_1_eab8a6e2.mp3', 0.22, 1.85, 0.05, 0.4),
    'listo': ('ui/success_1_6206314b.mp3', 0.0, 1.5, 0.004, 0.5),
    'toque': ('click/soft_ui_button_click_aa763a9d.mp3', 0.0, 0.14, 0.002, 0.05),
    'mensaje': ('pop/bubble_pop_54410e5a.mp3', 0.0, 0.22, 0.002, 0.05),
}
PICO = -3.0


def filtro(desde, hasta, entrada, salida, ganancia=0.0):
    dur = hasta - desde
    return (f'atrim={desde}:{hasta},asetpts=PTS-STARTPTS,aformat=channel_layouts=mono,'
            f'afade=t=in:st=0:d={entrada},afade=t=out:st={dur - salida:.3f}:d={salida},volume={ganancia:.2f}dB')


DESTINO.mkdir(parents=True, exist_ok=True)
for nombre, (archivo, desde, hasta, entrada, salida) in SONIDOS.items():
    origen = BIBLIOTECA / archivo
    medida = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(origen), '-af', filtro(desde, hasta, entrada, salida) + ',volumedetect', '-f', 'null', '-'],
                            capture_output=True, text=True).stderr
    pico = float(re.search(r'max_volume: (-?[\d.]+) dB', medida).group(1))
    salida_mp3 = DESTINO / f'{nombre}.mp3'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(origen), '-af', filtro(desde, hasta, entrada, salida, PICO - pico),
                    '-ar', '44100', '-ac', '1', '-codec:a', 'libmp3lame', '-q:a', '5', '-map_metadata', '-1', str(salida_mp3)], check=True)
    print(f'{nombre:8s} {hasta - desde:.2f} s  pico {pico:+.1f} -> {PICO:+.1f} dB  {salida_mp3.stat().st_size / 1024:.1f} KB')
