"""Compara métodos de detección de centroides en cuatro imágenes."""

import argparse
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np

UMBRAL = 25
DIRECTORIO_TRAIN = Path(__file__).resolve().parents[1] / "Datos/train/imagenes"
EJEMPLOS = [
    DIRECTORIO_TRAIN / f"train_{numero:06d}.png" for numero in (1, 2, 5, 8)
]


def centroides_de_mascara(mascara: np.ndarray) -> np.ndarray:
    """Calcula un centro (x, y) por componente conexa."""
    _, _, _, centroides = cv2.connectedComponentsWithStats(
        mascara.astype(np.uint8), connectivity=8
    )
    return centroides[1:]  # La etiqueta 0 corresponde al fondo.


def comparar_metodos(imagen: np.ndarray) -> list[tuple[str, np.ndarray]]:
    """Genera detecciones con el mismo umbral de intensidad."""
    suavizada = cv2.GaussianBlur(imagen.astype(np.float32), (3, 3), 0)
    dilatada = cv2.dilate(suavizada, np.ones((5, 5), dtype=np.uint8))
    mascaras = [
        ("Umbral directo", imagen > UMBRAL),
        ("Suavizado + umbral", suavizada > UMBRAL),
        ("Máximos tras suavizar", (suavizada == dilatada) & (suavizada > UMBRAL)),
    ]
    return [(nombre, centroides_de_mascara(mascara)) for nombre, mascara in mascaras]


def extraer_caracteristicas(
    centros: np.ndarray, forma_imagen: tuple[int, int], radio_px: float = 10.0
) -> tuple[np.ndarray, np.ndarray]:
    """Devuelve histogramas normalizados de distancias y de vecinos por centro."""
    alto, ancho = forma_imagen
    diagonal = np.hypot(alto, ancho)
    distancias = np.linalg.norm(centros[:, None, :] - centros[None, :, :], axis=2)
    pares = distancias[np.triu_indices(len(centros), k=1)]
    hist_distancias, _ = np.histogram(pares / diagonal, bins=10, range=(0, 1))

    # La diagonal de la matriz cuenta el propio centro.
    vecinos = np.count_nonzero(distancias <= radio_px, axis=1) - 1
    # Las categorías son 0, 1, 2, 3, 4 y 5 o más vecinos.
    hist_vecinos = np.bincount(np.minimum(vecinos, 5), minlength=6)

    return (
        hist_distancias / max(1, len(pares)),
        hist_vecinos / max(1, len(centros)),
    )


def mostrar_comparacion(imagenes: list[tuple[str, np.ndarray]]) -> None:
    _, ejes = plt.subplots(4, 3, figsize=(10, 11), layout="constrained")
    for (archivo, imagen), fila in zip(imagenes, ejes):
        for eje, (metodo, centros) in zip(fila, comparar_metodos(imagen)):
            eje.imshow(imagen, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
            eje.scatter(centros[:, 0], centros[:, 1], marker="+", color="red", s=18)
            eje.set_title(f"{metodo} · {len(centros)} puntos\n{archivo}", fontsize=9)
            eje.set_axis_off()
    plt.show()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("imagenes", type=Path, nargs="*", help="Cuatro imágenes PNG")
    args = parser.parse_args()
    rutas = args.imagenes or EJEMPLOS
    if len(rutas) != 4:
        parser.error("Indica cuatro imágenes o ejecuta el script sin argumentos.")

    imagenes = []
    for ruta in rutas:
        imagen = cv2.imread(str(ruta), cv2.IMREAD_GRAYSCALE)
        if imagen is None:
            parser.error(f"No se pudo leer la imagen: {ruta}")
        imagenes.append((ruta.name, imagen))
    mostrar_comparacion(imagenes)


if __name__ == "__main__":
    main()
