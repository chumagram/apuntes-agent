# Apuntes Agent

CLI local en Python para generar apuntes de reuniones y/o capacitaciones desde audios sincronizados por Google Drive Desktop.

Este proyecto no usa Google Drive API, Google Docs API, Google Cloud, OAuth ni credenciales de Google. Trabaja solamente con carpetas locales que Google Drive Desktop sincroniza en la PC.

## Flujo de trabajo

1. Grabas audios con el celular.
2. Subes los audios manualmente a una carpeta de Google Drive.
3. Google Drive Desktop sincroniza esa carpeta en la PC.
4. La CLI procesa los archivos desde la carpeta local.
5. Whisper transcribe localmente, usando CUDA si esta disponible.
6. Opcionalmente Ollama formaliza el texto.
7. La CLI genera `.txt`, `.md` y `.docx` en una carpeta local sincronizada.
8. El audio original se mueve a `Procesados`.
9. El estado queda registrado en un JSON local para evitar reprocesos.

## Requisitos

- Python 3.10 o superior.
- Google Drive Desktop instalado y sincronizando carpetas locales.
- FFmpeg disponible en el sistema si algun formato de audio lo requiere.
- Para GPU NVIDIA: drivers actualizados y CUDA/cuDNN compatibles con `faster-whisper`.
- Ollama instalado solo si vas a ejecutar con `--ollama true`.

## 1. Instalar Python

Descarga Python desde:

```text
https://www.python.org/downloads/
```

Durante la instalacion en Windows, marca la opcion `Add python.exe to PATH`.

Verifica la instalacion:

```bash
python --version
```

## 2. Crear entorno virtual

Desde la raiz del proyecto:

```bash
python -m venv .venv
```

Activar en Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activar en macOS/Linux:

```bash
source .venv/bin/activate
```

## 3. Instalar dependencias

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Si `faster-whisper` informa problemas con audio, instala FFmpeg y confirma que este en el `PATH`:

```bash
ffmpeg -version
```

## 4. Instalar CUDA si corresponde

La CLI detecta CUDA automaticamente. Si CUDA esta disponible, usa GPU; si no, continua con CPU y muestra una advertencia.

Para una RTX 3070 Ti, instala:

- Driver NVIDIA actualizado.
- CUDA Toolkit compatible con tu version de `faster-whisper`/CTranslate2.
- cuDNN si tu instalacion de CTranslate2 lo requiere.

En Windows, despues de instalar, reinicia la terminal y prueba:

```bash
nvidia-smi
```

Luego ejecuta la CLI. Si aparece el mensaje `CUDA detectado`, Whisper esta corriendo en GPU.

## 5. Instalar Ollama

Descarga Ollama desde:

```text
https://ollama.com/download
```

Verifica que el servicio este activo:

```bash
ollama --version
```

## 6. Descargar un modelo de Ollama

Ejemplo:

```bash
ollama pull llama3.1
```

El nombre del modelo debe coincidir con `OLLAMA_MODEL` en `.env`.

## 7. Configurar `.env`

Copia el ejemplo:

```bash
copy .env.example .env
```

En macOS/Linux:

```bash
cp .env.example .env
```

Edita `.env`:

```env
AUDIO_INPUT_DIR=C:/Users/TU_USUARIO/My Drive/Reuniones/Audios
PROCESSED_AUDIO_DIR=C:/Users/TU_USUARIO/My Drive/Reuniones/Audios/Procesados
OUTPUT_DIR=C:/Users/TU_USUARIO/My Drive/Reuniones/Apuntes
ERROR_DIR=C:/Users/TU_USUARIO/My Drive/Reuniones/Audios/Errores
PROCESSED_STATE_PATH=./data/processed_state.json
WHISPER_MODEL=medium
OLLAMA_MODEL=llama3.1
OLLAMA_BASE_URL=http://localhost:11434
```

Formatos soportados: `mp3`, `m4a`, `wav`, `mp4`, `aac`, `ogg`, `flac`.

## 8. Usar Google Drive Desktop

Configura Google Drive Desktop para sincronizar una carpeta local, por ejemplo:

```text
C:/Users/TU_USUARIO/My Drive/Reuniones
```

Dentro de esa carpeta puedes usar:

```text
Reuniones/
  Audios/
  Audios/Procesados/
  Audios/Errores/
  Apuntes/
```

El script solo lee y escribe archivos locales. Google Drive Desktop se encarga de sincronizarlos.

## 9. Ejecutar

Transcripcion literal:

```bash
python main.py
```

Transcripcion y formalizacion con Ollama:

```bash
python main.py --ollama true
```

Ver que archivos procesaria sin ejecutar Whisper ni mover audios:

```bash
python main.py --dry-run
```

Reprocesar aunque el archivo ya figure como procesado:

```bash
python main.py --force
```

Combinar opciones:

```bash
python main.py --ollama true --force
```

## Archivos de salida

Por cada audio se generan:

```text
<fecha>_<nombre_audio>_transcripcion.txt
<fecha>_<nombre_audio>_apunte.md
<fecha>_<nombre_audio>_apunte.docx
```

El apunte final incluye:

- Titulo con nombre del archivo y fecha.
- Datos del archivo.
- Modo de procesamiento.
- Contenido final.
- Separador final.

## Estado local

`PROCESSED_STATE_PATH` guarda un JSON con los audios procesados y sus salidas. Por defecto queda en:

```text
./data/processed_state.json
```

Ese archivo esta ignorado por git mediante `.gitignore`.

## Errores frecuentes

### Falta configurar una variable de entorno

Revisa que exista `.env` y que todas estas variables tengan valor:

```text
AUDIO_INPUT_DIR
PROCESSED_AUDIO_DIR
OUTPUT_DIR
ERROR_DIR
PROCESSED_STATE_PATH
WHISPER_MODEL
OLLAMA_MODEL
```

### Whisper corre en CPU

Si ves `CUDA no esta disponible`, revisa:

```bash
nvidia-smi
```

Tambien confirma que instalaste dependencias compatibles con CUDA. El proceso sigue funcionando en CPU, pero sera mas lento.

### Ollama no responde

Verifica que Ollama este ejecutandose:

```bash
ollama list
```

Confirma que `OLLAMA_BASE_URL` sea:

```text
http://localhost:11434
```

### Modelo de Ollama inexistente

Si `OLLAMA_MODEL=llama3.1`, ejecuta:

```bash
ollama pull llama3.1
```

### Permisos o archivos bloqueados

Si Google Drive Desktop esta sincronizando un audio en ese momento, el archivo puede estar bloqueado o incompleto. Espera a que termine la sincronizacion y vuelve a ejecutar.

### El audio se reprocesa

La CLI identifica archivos por SHA-256. Si modificas el audio, cambia su identificador y se considera un archivo nuevo. Usa `--force` solo cuando quieras reprocesar intencionalmente.
