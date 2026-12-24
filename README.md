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


