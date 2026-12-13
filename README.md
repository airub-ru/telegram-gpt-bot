# Telegram-бот с GPT, Claude и Grok на aiogram 3

Шаблон Telegram-бота, который отвечает с помощью нейросетей через API [airub](https://airub.ru). Бот работает в России, запросы оплачиваются в рублях с баланса airub. Один ключ даёт доступ к GPT, Claude, Grok и другим моделям.

Что умеет бот:

- печатает ответ по мере генерации, как в ChatGPT;
- помнит контекст разговора, команда `/reset` начинает его заново;
- переключает модель командой `/model`;
- отвечает на картинки: пришлите фото с вопросом в подписи;
- разбивает длинный ответ на несколько сообщений;
- пускает только тех, кого вы указали в настройках, чтобы чужие люди не тратили ваш баланс.

Код занимает около 300 строк на Python, его легко дописать под свою задачу.

## Что понадобится

1. Токен бота. Напишите [@BotFather](https://t.me/BotFather) команду `/newbot` и скопируйте токен, который он пришлёт.
2. Ключ API airub. Зарегистрируйтесь на [airub.ru](https://airub.ru), пополните баланс и создайте ключ в Личном кабинете. Ключ начинается с `sk-airub-`.
3. Python 3.10 или новее либо Docker.

## Настройка

Скачайте репозиторий и создайте файл настроек из примера:

```bash
git clone https://github.com/airub-ru/telegram-gpt-bot.git
cd telegram-gpt-bot
cp .env.example .env
```

Откройте `.env` и впишите токен бота и ключ airub:

```
BOT_TOKEN=123456789:AAE...
AIRUB_API_KEY=sk-airub-...
ALLOWED_USERS=
```

В `ALLOWED_USERS` перечислите через запятую Telegram ID тех, кому можно писать боту. Свой ID вы узнаете у самого бота: запустите его с пустым `ALLOWED_USERS`, напишите ему что-нибудь, потом впишите ID и перезапустите. Если оставить поле пустым, ботом сможет пользоваться любой, кто его найдёт, и запросы будут списываться с вашего баланса.

## Запуск

Через Docker:

```bash
docker compose up -d --build
```

Без Docker:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m bot.main
```

На Windows вместо `source .venv/bin/activate` выполните `.venv\Scripts\activate`.

Откройте бота в Telegram и отправьте `/start`.

## Команды

| Команда | Что делает |
|---|---|
| `/start`, `/help` | Подсказка и текущая модель |
| `/model` | Выбор модели кнопками |
| `/reset` | Очищает историю разговора |

## Модели

По умолчанию в выборе стоят `claude-sonnet-5-5`, `claude-haiku-5-5`, `gpt-5.5`, `gpt-5.4-mini` и `grok-4.7`. Список меняется в `.env`:

```
DEFAULT_MODEL=gpt-5.4-mini
MODELS=gpt-5.4-mini,claude-sonnet-5-5,grok-4.7
```

Названия моделей и цены смотрите на странице [airub.ru/models](https://airub.ru/models). Все модели из списка по умолчанию понимают картинки.

## Остальные настройки

| Переменная | По умолчанию | Что задаёт |
|---|---|---|
| `SYSTEM_PROMPT` | «Ты полезный ассистент…» | Инструкция для модели перед каждым разговором |
| `HISTORY_LIMIT` | `20` | Сколько последних сообщений бот передаёт модели |
| `AIRUB_BASE_URL` | `https://api.airub.ru/v1` | Адрес API |

История хранится в памяти и пропадает после перезапуска бота. Если она нужна надолго, замените класс `ChatStore` в `bot/history.py` на хранение в базе.

## Устройство

```
bot/
  main.py      запуск и регистрация команд
  config.py    настройки из .env
  handlers.py  команды, текст, картинки, вывод ответа частями
  llm.py       запросы к airub через библиотеку openai
  history.py   история и выбранная модель для каждого пользователя
tests/         тесты истории и нарезки длинных ответов
```

Бот обращается к airub через официальную библиотеку `openai`, указав адрес `https://api.airub.ru/v1`. Так же подключаются и другие программы, которые умеют работать с API в формате OpenAI.

Тесты запускаются без токенов и без установки зависимостей:

```bash
python3 -m unittest discover tests
```

## Ссылки

- Документация airub: [airub.ru/docs](https://airub.ru/docs)
- Подключение других программ (Cursor, Claude Code, n8n и другие): [airub.ru/connect](https://airub.ru/connect)
- Claude Code в России: [airub-ru/claude-code-russia](https://github.com/airub-ru/claude-code-russia)

Вопросы по airub: support@airub.ru

## Лицензия

MIT
