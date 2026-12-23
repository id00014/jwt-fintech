# JWT-аутентификация для финтех-API
Учебный проект по дисциплине «Инструменты разработки в финтехе», тема № 5.

## Запуск (Python 3.10+)
Откройте папку в VS Code или PyCharm. В терминале:
```bash
python -m venv .venv
```
Windows PowerShell:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```
macOS/Linux:
```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --reload
```
Если Python запускается командой python3 или py, используйте её при создании окружения.

Документация: http://127.0.0.1:8000/docs

## Демонстрационные аккаунты
| Логин | Пароль | Роль |
|---|---|---|
| client | ClientDemo2026! | client |
| admin | AdminDemo2026! | admin |

Для входа в Swagger нажмите Authorize, введите логин и пароль (client_id и client_secret оставьте пустыми), нажмите Authorize. Выполните GET /api/v1/me, GET /api/v1/portfolio и GET /api/v1/admin/users. Для client последний запрос вернёт 403. Выйдите (Logout), войдите как admin и повторите запрос: 200.

## Эндпоинты
| Метод | Путь | Доступ |
|---|---|---|
| GET | /api/v1/health | Все |
| POST | /api/v1/token | Все, с валидным логином и паролем |
| GET | /api/v1/me | client, admin |
| GET | /api/v1/portfolio | client, admin (собственные позиции) |
| GET | /api/v1/admin/users | admin |

Токен передаётся в заголовке Authorization: Bearer TOKEN. Срок действия - 15 минут. В токене есть sub, exp, iat, iss, aud; подпись HS256. Роль проверяется по серверному справочнику. Для паролей используется PBKDF2-HMAC-SHA256 (600 000 итераций и случайная соль), сравнение через compare_digest.

## Автоматические тесты
В другом терминале из папки проекта:
```powershell
.\.venv\Scripts\python.exe -m unittest -v
```
Для macOS/Linux используйте .venv/bin/python вместо Windows-пути. Сервер для тестов не нужен: TestClient отправляет запросы непосредственно приложению. Файл test_results.txt содержит фактический вывод проведённого теста. Все 12 сценариев пройдены.

## Проверка через curl
PowerShell (в Linux/macOS используйте curl вместо curl.exe):
```powershell
curl.exe -i http://127.0.0.1:8000/api/v1/health
curl.exe -i -X POST http://127.0.0.1:8000/api/v1/token -d "username=client&password=ClientDemo2026!"
curl.exe -i http://127.0.0.1:8000/api/v1/me
```
Скопируйте access_token из ответа POST, замените TOKEN в командах реальным значением:
```powershell
curl.exe -i http://127.0.0.1:8000/api/v1/me -H "Authorization: Bearer TOKEN"
curl.exe -i http://127.0.0.1:8000/api/v1/admin/users -H "Authorization: Bearer TOKEN"
```
Ожидаются 200 на /me и 403 для client на /admin/users.

## Ограничения
Это локальный учебный прототип. Аккаунты демонстрационные; в реальном сервисе их нельзя использовать. Данные портфеля условные, без операций с деньгами. Секрет генерируется при старте, поэтому токены перестают работать после рестарта (если не установлен JWT_SECRET). Нет базы данных, refresh-токенов, отзыва токенов, rate limiting, MFA или централизованного журнала. Для эксплуатации нужны HTTPS, управление секретами, проверка всех прав, защита от перебора, аудит и внешний провайдер идентификации. Пример выдачи токена по паролю предназначен только для локального обучения.

## Репозиторий
Архив содержит готовые файлы для GitHub/GitLab. Создайте пустой приватный репозиторий в своём аккаунте, затем:
```bash
git init
git add .
git commit -m "JWT authentication demo"
git branch -M main
git remote add origin URL_ВАШЕГО_РЕПОЗИТОРИЯ
git push -u origin main
```
Замените URL на HTTPS-адрес созданного репозитория. Не выкладывайте реальные секреты, пароли и токены.
