document.addEventListener('DOMContentLoaded', () => {
    const allMovieContainers = document.querySelectorAll('.pelicula-contenedor');
    const videoOverlay = document.querySelector('.video-overlay');
    const videoPlayer = videoOverlay ? videoOverlay.querySelector('video') : null;
    const closeButton = videoOverlay ? videoOverlay.querySelector('.close-button') : null;
    const suggestionsContainer = document.querySelector('.video-suggestions'); // Asegúrate de tener este elemento en tu HTML si usas sugerencias
    const suggestionsRow = document.querySelector('.suggestions-row'); // Asegúrate de tener este elemento en tu HTML si usas sugerencias

    let currentMovieGenre = null;

    allMovieContainers.forEach(contenedor => {
        contenedor.addEventListener('click', () => {
            if (!videoPlayer) {
                console.error("Error: No se encontró el elemento de video.");
                return;
            }

            const videoSrc = contenedor.dataset.videoSrc;
            currentMovieGenre = contenedor.dataset.genero;

            console.log("Clic en película:", contenedor.querySelector('.pelicula-titulo').textContent);
            console.log("Fuente del video:", videoSrc);
            console.log("Género:", currentMovieGenre);

            videoPlayer.src = videoSrc;
            videoOverlay.style.display = 'flex';
            if (suggestionsContainer) {
                suggestionsContainer.style.display = 'none';
            }

            console.log("Intentando reproducir video...");
            videoPlayer.play()
                .then(() => {
                    console.log("El video se está reproduciendo.");
                })
                .catch(error => {
                    console.error("Error al reproducir el video:", error);
                });
        });
    });

    if (videoPlayer) {
        videoPlayer.addEventListener('ended', () => {
            if (currentMovieGenre && suggestionsRow) {
                suggestionsRow.innerHTML = '';
                allMovieContainers.forEach(suggestion => {
                    if (suggestion.dataset.genero === currentMovieGenre && suggestion.dataset.videoSrc !== videoPlayer.src) {
                        const suggestionItem = document.createElement('div');
                        suggestionItem.classList.add('suggestion-item');
                        const img = document.createElement('img');
                        img.src = suggestion.querySelector('.pelicula-imagen').src;
                        img.alt = suggestion.querySelector('.pelicula-imagen').alt;
                        suggestionItem.appendChild(img);
                        suggestionItem.addEventListener('click', () => {
                            const newVideoSrc = suggestion.dataset.videoSrc;
                            videoPlayer.src = newVideoSrc;
                            videoPlayer.play();
                            if (suggestionsContainer) {
                                suggestionsContainer.style.display = 'none';
                            }
                            currentMovieGenre = suggestion.dataset.genero;
                        });
                        suggestionsRow.appendChild(suggestionItem);
                    }
                });
                if (suggestionsContainer) {
                    suggestionsContainer.style.display = 'block';
                }
            }
        });
    } else {
        console.error("Error: El elemento videoPlayer es nulo.");
    }

    if (closeButton) {
        closeButton.addEventListener('click', () => {
            if (videoPlayer) {
                videoPlayer.pause();
                videoPlayer.currentTime = 0;
            }
            videoOverlay.style.display = 'none';
            if (suggestionsContainer) {
                suggestionsContainer.style.display = 'none';
            }
            currentMovieGenre = null;
        });
    } else {
        console.error("Error: No se encontró el botón de cerrar.");
    }
});