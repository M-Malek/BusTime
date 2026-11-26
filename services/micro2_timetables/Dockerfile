# Utwórz obraz bazowy
FROM python:3.11-slim
# Ustaw katalog roboczy
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
# lepsze logi w Docker
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Skopiuj plik requirements.txt z wymaganymi bibliotekami
COPY services/micro2_timetables/requirements.txt ./requirements.txt

# Zainstaluj wymagane biblioteki
RUN pip install --no-cache-dir -r requirements.txt

# Use the workspace copy so the image includes the current SQS endpoint fix.
COPY libs/ztm_tools/ ./libs/ztm_tools/
RUN pip install --no-cache-dir ./libs/ztm_tools

# Kopiuj potrzebny kod mikroserwisu
COPY services/micro2_timetables/src/ ./src/
COPY services/micro2_timetables/main.py .

# Uruchom mikroserwis
CMD ["python", "main.py"]
