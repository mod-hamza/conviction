# The tests run inside the build, so a commit that breaks one can never become an image.
FROM python:3.12-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

FROM base AS test
RUN python -m pytest -q -p no:cacheprovider && python -m conviction final > /tested

FROM base
# Copying a file from the test stage is what makes Docker run it.
COPY --from=test /tested /tested
USER nobody
EXPOSE 8501
CMD ["streamlit", "run", "dashboard.py", "--server.headless=true", "--server.port=8501", "--server.fileWatcherType=none"]
