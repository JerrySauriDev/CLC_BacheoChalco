# Recuperación de configuración y evidencias desde otra instalación.
from __future__ import annotations
import argparse
import shutil
from pathlib import Path

ARCHIVOS = (
    '.env',
    'datos_locales/vialidades_chalco.geojson',
    'datos_locales/metadatos_capa_local.json',
    'datos_locales/red_vial_chalco.gpkg',
)

def migrar(origen: Path, destino: Path):
    origen, destino = Path(origen).resolve(), Path(destino).resolve()
    if not origen.is_dir():
        raise FileNotFoundError(f'No se encontró la carpeta de origen: {origen}')
    if origen == destino:
        raise ValueError('La carpeta anterior y la nueva son la misma.')
    cambios = []
    for relativa in ARCHIVOS:
        original = origen / relativa
        final = destino / relativa
        if not original.is_file():
            continue
        if final.exists():
            cambios.append(f'YA EXISTE, no se sobrescribe: {relativa}')
            continue
        final.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, final)
        cambios.append(f'Copiado: {relativa}')
    fotos_antes = origen / 'datos_privados' / 'evidencias'
    fotos_despues = destino / 'datos_privados' / 'evidencias'
    if fotos_antes.is_dir():
        fotos_despues.mkdir(parents=True, exist_ok=True)
        for f in fotos_antes.iterdir():
            if f.is_file() and f.suffix.lower() == '.jpg':
                final = fotos_despues / f.name
                if not final.exists():
                    shutil.copy2(f, final)
        cambios.append('Fotografías locales existentes: conservadas sin sobrescribir')
    return cambios

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--origen', required=True, help='Carpeta del proyecto anterior')
    args = parser.parse_args()
    raiz = Path(__file__).resolve().parent.parent
    for nota in migrar(Path(args.origen), raiz):
        print(nota)
    print('Migración completada. SQL Server no fue modificado.')
