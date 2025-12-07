import pandas as pd


class ModeloTabular:
    """
    Modelo para el punto 6 (CSV):
    - Carga un archivo CSV
    - Devuelve encabezados, datos para tabla y columnas numéricas para graficar
    """

    def __init__(self):
        self.df = None

    def cargar_csv(self, ruta):
        self.df = pd.read_csv(ruta)
        return self.df

    def columnas(self):
        return list(self.df.columns) if self.df is not None else []

    def columnas_numericas(self):
        if self.df is None:
            return []
        return list(self.df.select_dtypes(include="number").columns)

    def datos_tabla(self):
        if self.df is None:
            return [], []
        headers = list(self.df.columns)
        rows = self.df.values.tolist()
        return headers, rows

    def datos_columnas(self, columnas):
        if self.df is None:
            return {}
        datos = {}
        for col in columnas:
            if col and col in self.df.columns:
                datos[col] = self.df[col].values
        return datos
