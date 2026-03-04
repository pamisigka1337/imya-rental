# IMYA Rental — фото загрузчик

## Что добавлено
- Backend на Python (`server.py`) для приёма фото на `/api/upload`.
- Сохранение загруженных файлов в папку `uploads/`.
- Выдача загруженных файлов по URL вида `/uploads/<filename>`.
- Frontend отправляет изображения на backend и показывает превью уже сохранённых файлов.

## Как запустить
```bash
cd /workspace/imya-rental
python3 server.py
```

Откройте в браузере: `http://localhost:4173`

## Ограничения
- Разрешённые форматы: `.jpg`, `.jpeg`, `.png`, `.webp`, `.gif`
- Максимальный размер файла: `10 MB`


## Если нет `index.html`
Даже если файл `index.html` случайно удалён, сервер всё равно отдаст встроенную fallback-страницу по `/`.

## Как выложить на GitHub и скачать ZIP
1. Создайте пустой репозиторий на GitHub (например `imya-rental`).
2. В терминале проекта выполните:

```bash
git remote add origin https://github.com/<ваш_логин>/imya-rental.git
git push -u origin work
```

3. После push скачать ZIP можно по кнопке **Code → Download ZIP**
   или по ссылке:

```text
https://github.com/<ваш_логин>/imya-rental/archive/refs/heads/work.zip
```

4. Внутри ZIP будет `index.html` в корне проекта.
