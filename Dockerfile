FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY bot ./bot
# Бот работает от обычного пользователя, без прав администратора в контейнере
RUN useradd --create-home --uid 10001 bot
USER bot
CMD ["python", "-m", "bot.main"]
