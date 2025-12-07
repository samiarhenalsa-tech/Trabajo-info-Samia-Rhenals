import numpy as np
import scipy.io as sio


class ModeloSenales:
    """
    Modelo para el punto 5:
    - Carga archivos .mat con variables 'ecg', 'fs', 'time'
    - Calcula FFT por canal y frecuencia dominante
    - Calcula desviación estándar según eje
    """

    def __init__(self):
        self.ecg = None
        self.fs = None
        self.time = None

    def cargar_mat(self, ruta):
        datos = sio.loadmat(ruta)
        ecg = np.array(datos["ecg"])
        if ecg.ndim == 1:
            ecg = ecg.reshape(1, -1)
        self.ecg = ecg
        self.fs = float(np.array(datos["fs"]).squeeze())
        self.time = np.array(datos["time"]).squeeze()
        return self.ecg, self.fs, self.time

    def num_canales(self):
        return self.ecg.shape[0] if self.ecg is not None else 0

    def fft_canal(self, idx):
        x = self.ecg[idx, :]
        n = len(x)
        freqs = np.fft.rfftfreq(n, d=1.0 / self.fs)
        espectro = np.abs(np.fft.rfft(x))
        return freqs, espectro

    def frecuencias_dominantes(self):
        res = []
        for i in range(self.num_canales()):
            freqs, spec = self.fft_canal(i)
            if len(spec) > 1:
                idx_max = np.argmax(spec[1:]) + 1
            else:
                idx_max = 0
            res.append((i, freqs[idx_max], spec[idx_max]))
        return res

    def desviacion_estandar(self, eje: int):
        return np.std(self.ecg, axis=eje)
