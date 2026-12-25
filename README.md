# FastAI v2

FastAPI-бекенд для генерации сайтов через DeepSeek + Unsplash

## Репозиторий для бэкенд-разработчиков.

Инструкции и справочная информация по разворачиванию локальной инсталляции собраны
в документе [CONTRIBUTING.md](./CONTRIBUTING.md).

## Схемы

https://gitlab.dvmn.org/root/fastapi-articles/-/wikis/fastai/backend_local_installation.drawio.png

https://gitlab.dvmn.org/root/fastapi-articles/-/wikis/fastai/backend_prod_installation.drawio.png

https://gitlab.dvmn.org/root/fastapi-articles/-/wikis/fastai/backend_decomposition.drawio.png

## Переменные окружения

В репозитории присутствует файл example.env со списком необходимых переменных для примера. Необходимо скопировать содержимое в свой файл .env
Как получить токен DeepSeek:
DeepSeek необходим для генерации HTML-кода по запросу пользователя. Для работы с ним потребуется оплатить доступ к серверам [API DeepSeek](https://api-docs.deepseek.com/quick_start/pricing/). Достаточно 1 доллара, чтобы хватило на все тесты в рамках обучения.
Как получить токен Unsplash:
Unsplash предоставляет бесплатное API для поиска изображений в фотостоке. Подобранные изображения добавляются на сгенерированный сайт.

- Зарегистрируйте аккаунт по [ссылке](https://unsplash.com/documentation#creating-a-developer-account)
- Создайте [demo-приложение](https://unsplash.com/oauth/applications)
- Скопируйте токен доступа, [скриншот](https://dvmn.org/media/filer_public/de/2f/de2fe81a-6823-4d85-a9a5-0033675fd39a/screenshot.png)

## Как вести разработку

Код проекта находится в папке `/src`.

Находясь в корневой директории проекта, запустить проект можно командой:

```shell
$ fastapi dev src/main.py
```

- Приложение http://127.0.0.1:8000/
- Swagger: http://127.0.0.1:8000/docs


## Minio

### Установка и запуск

```shell
# скачать и сделать исполняемым
$ wget https://dl.min.io/server/minio/release/linux-amd64/minio -O minio
chmod +x minio

# запустить
$ ./minio server ~/minio-data --console-address ":9001"
```

Получите логин (MINIO_ACCESS_KEY в .env) и пароль (MINIO_SECRET_KEY в .env).

### Настройка бакета и публичного доступа

После запуска MinIO создайте бакет sites и разрешите анонимное чтение. Это можно сделать через веб-консоль(https"//localhost:9001) или через MinIO Client:

```shell
# подключить alias
$ mc alias set local http://localhost:9000 minioadmin minioadmin

# создать бакет
$ mc mb --ignore-existing local/sites

# разрешить публичное чтение (необходимо для ссылок из бакета)
$ mc anonymous set download local/sites
```

Сгенерированный файл необходимо загрузить в бакет сначала вручную.

Настройки для MinIO в .env:

- MINIO__ENDPOINT=localhost:9000
- MINIO__ACCESS_KEY=ваш логин
- MINIO__SECRET_KEY=ваш пароль
- MINIO__BUCKET=sites
- MINIO__REGION=auto
- MINIO__SECURE=False
- MINIO__CONNECT_TIMEOUT=5
- MINIO__READ_TIMEOUT=10
- MINIO__MAX_POOL_CONNECTIONS=10

Настройки для Gotenberg в .env

- GOTENBERG__URL=https://demo.gotenberg.dev
- GOTENBERG__WIDTH=1200
- GOTENBERG__FORMAT=png
- GOTENBERG__MAX_CONNECTIONS=5
- GOTENBERG__TIMEOUT=40
- GOTENBERG__WAIT_DELAY=8

Примеры публичных адресов для файлов в бакете

- http://localhost:9000/sites/index.htm
- http://localhost:9000/sites/index.png






