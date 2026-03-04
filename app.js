const photoInput = document.getElementById('photoInput');
const previewGrid = document.getElementById('previewGrid');
const statusMessage = document.getElementById('status');
const uploadZone = document.getElementById('uploadZone');

const MAX_FILE_SIZE_MB = 10;

function bytesToMb(bytes) {
  return bytes / (1024 * 1024);
}

function setStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.style.color = isError ? '#dc2626' : '#334155';
}

function clearPreview() {
  previewGrid.replaceChildren();
}

function createPreviewCard(fileInfo) {
  const card = document.createElement('article');
  card.className = 'preview-card';

  const image = document.createElement('img');
  image.src = fileInfo.url;
  image.alt = fileInfo.name;

  const caption = document.createElement('p');
  caption.textContent = `${fileInfo.name} · ${bytesToMb(fileInfo.size).toFixed(2)} MB`;

  card.append(image, caption);
  return card;
}

function isImage(file) {
  return file.type.startsWith('image/');
}

function validateFiles(files) {
  const validFiles = [];

  files.forEach((file) => {
    if (!isImage(file)) {
      setStatus(`Файл «${file.name}» не является изображением.`, true);
      return;
    }

    if (bytesToMb(file.size) > MAX_FILE_SIZE_MB) {
      setStatus(`Файл «${file.name}» превышает ${MAX_FILE_SIZE_MB}MB.`, true);
      return;
    }

    validFiles.push(file);
  });

  return validFiles;
}

async function uploadFiles(files) {
  const formData = new FormData();
  files.forEach((file) => formData.append('photos', file));

  const response = await fetch('/api/upload', {
    method: 'POST',
    body: formData,
  });

  const payload = await response.json();

  if (!response.ok) {
    throw new Error(payload.error || 'Ошибка загрузки');
  }

  return payload.uploaded;
}

async function handleSelectedFiles(fileList) {
  const files = Array.from(fileList);

  if (!files.length) {
    setStatus('Файлы не выбраны.', true);
    return;
  }

  const validFiles = validateFiles(files);

  if (!validFiles.length) {
    if (!statusMessage.textContent) {
      setStatus('Подходящих изображений не найдено.', true);
    }
    clearPreview();
    return;
  }

  setStatus('Загружаем файлы...');

  try {
    const uploadedFiles = await uploadFiles(validFiles);
    clearPreview();
    uploadedFiles.forEach((file) => previewGrid.append(createPreviewCard(file)));
    setStatus(`Успешно загружено ${uploadedFiles.length} фото.`);
  } catch (error) {
    clearPreview();
    setStatus(error.message, true);
  }
}

photoInput.addEventListener('change', async (event) => {
  await handleSelectedFiles(event.target.files);
});

uploadZone.addEventListener('dragover', (event) => {
  event.preventDefault();
  uploadZone.classList.add('drag-over');
});

uploadZone.addEventListener('dragleave', () => {
  uploadZone.classList.remove('drag-over');
});

uploadZone.addEventListener('drop', async (event) => {
  event.preventDefault();
  uploadZone.classList.remove('drag-over');
  await handleSelectedFiles(event.dataTransfer.files);
});
