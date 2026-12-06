# Generación del hash de acceso técnico; no guarda contraseñas.
import getpass
import hashlib
import secrets

clave = getpass.getpass('Crea una contraseña técnica (mínimo 12 caracteres): ')
confirmacion = getpass.getpass('Repítela: ')
if clave != confirmacion or len(clave) < 12:
    raise SystemExit('Las contraseñas no coinciden o tienen menos de 12 caracteres.')
sal = secrets.token_bytes(16)
iteraciones = 260000
hash_hex = hashlib.pbkdf2_hmac('sha256', clave.encode('utf-8'), sal, iteraciones).hex()
print('Pega SOLO esta línea en el archivo .env:')
print(f'TECH_PASSWORD_HASH=pbkdf2_sha256${iteraciones}${sal.hex()}${hash_hex}')

