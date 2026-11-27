"""Pruebas unitarias (verificación del modelo).

Ejecutar desde la carpeta parqueaderos:
    python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from simulacion import config, estadistica as est, teoria  # noqa: E402
from simulacion.modelo import (Usuarios, atender_cola_unica, atender_fifo,  # noqa: E402
                               atender_fifo_eventos, generar_usuarios, metricas,
                               parametros_tipos, simular_salida)


def usuarios_manual(llegadas, servicios):
    n = len(llegadas)
    return Usuarios(tipo=np.zeros(n, dtype=int), llegada=np.array(llegadas, float),
                    servicio=np.array(servicios, float), cajero=np.zeros(n, dtype=int))


class TestServidor(unittest.TestCase):
    def test_traza_a_mano(self):
        """Caso calculado a mano: llegadas 0,1,5 ; servicios 2,2,1."""
        u = atender_fifo(usuarios_manual([0, 1, 5], [2, 2, 1]))
        np.testing.assert_allclose(u.inicio, [0, 2, 5])
        np.testing.assert_allclose(u.fin, [2, 4, 6])
        np.testing.assert_allclose(u.espera, [0, 1, 0])

    def test_acoplamiento_lindley_vs_eventos(self):
        """Dos implementaciones distintas deben dar exactamente lo mismo."""
        rng = np.random.default_rng(7)
        p, ms, ml = parametros_tipos()
        for _ in range(20):
            u = atender_fifo(generar_usuarios(rng, 720, p, ms, ml))
            ini, fin = atender_fifo_eventos(u.llegada, u.servicio)
            np.testing.assert_allclose(ini, u.inicio)
            np.testing.assert_allclose(fin, u.fin)

    def test_fifo_y_no_negativos(self):
        rng = np.random.default_rng(3)
        u = simular_salida(rng)
        self.assertTrue(np.all(u.espera >= -1e-12))
        for k in range(config.CAJEROS_BASE):
            m = u.cajero == k
            self.assertTrue(np.all(np.diff(u.inicio[m]) >= 0))       # orden FIFO
            self.assertTrue(np.all(u.inicio[m][1:] >= u.fin[m][:-1] - 1e-9))  # sin solapes

    def test_cola_unica_con_muchos_servidores_no_espera(self):
        rng = np.random.default_rng(5)
        p, ms, ml = parametros_tipos()
        u = atender_cola_unica(generar_usuarios(rng, 720, p, ms, ml), c=200)
        self.assertAlmostEqual(float(u.espera.max()), 0.0)

    def test_caso_extremo_servicio_casi_cero(self):
        """Si el servicio es casi instantáneo, nadie espera y rho -> 0."""
        rng = np.random.default_rng(9)
        u = simular_salida(rng, factor_servicio={t: 1e-9 for t in config.TIPOS})
        m = metricas(u, config.T_SIM, cajero=0)
        self.assertLess(m["wq"], 1e-6)
        self.assertLess(m["rho"], 1e-6)


class TestEntradas(unittest.TestCase):
    def test_proporciones_y_medias(self):
        rng = np.random.default_rng(11)
        p, ms, ml = parametros_tipos()
        u = generar_usuarios(rng, 400_000, p, ms, ml)
        for k, nombre in enumerate(config.NOMBRES_TIPOS):
            m = u.tipo == k
            self.assertAlmostEqual(m.mean(), config.TIPOS[nombre]["p"], delta=0.01)
            self.assertAlmostEqual(u.servicio[m].mean(), config.TIPOS[nombre]["media_servicio"],
                                   delta=0.05 * config.TIPOS[nombre]["media_servicio"])
        self.assertAlmostEqual(np.diff(u.llegada).mean(), float(np.dot(p, ml)), delta=0.1)


class TestValidacionTeorica(unittest.TestCase):
    def test_mm1_lento(self):
        """Tipo Lento solo: M/M/1 con rho = 0.8. Error < 5 % en L y Wq."""
        rng = np.random.default_rng(13)
        d = config.TIPOS["Lento"]
        u = atender_fifo(generar_usuarios(rng, 300_000, np.array([1.0]),
                                          np.array([d["media_servicio"]]),
                                          np.array([d["media_llegada"]])))
        m = metricas(u, 300_000, 5_000)
        t = teoria.mm1(d["media_llegada"], d["media_servicio"])
        self.assertLess(abs(m["L"] - t["L"]) / t["L"], 0.05)
        self.assertLess(abs(m["wq"] - t["Wq"]) / t["Wq"], 0.05)
        self.assertLess(abs(m["rho"] - t["rho"]) / t["rho"], 0.02)

    def test_ley_de_little(self):
        rng = np.random.default_rng(17)
        u = simular_salida(rng, T=50_000)
        m = metricas(u, 50_000, 0, cajero=0)
        lam = m["n"] / 50_000
        self.assertLess(abs(m["L"] - lam * m["w"]) / m["L"], 0.02)


class TestEstadistica(unittest.TestCase):
    def test_ic_contiene_media(self):
        x = np.random.default_rng(1).normal(10, 2, 500)
        ic = est.ic_media(x)
        self.assertTrue(ic["li"] < 10 < ic["ls"])

    def test_media_acumulada(self):
        np.testing.assert_allclose(est.media_acumulada([2, 4, 6]), [2, 3, 4])

    def test_mser_detecta_escalon(self):
        y = np.r_[np.linspace(0, 10, 50), np.full(200, 10.0)]
        d = est.mser(y + np.random.default_rng(2).normal(0, 0.2, 250))
        self.assertTrue(30 <= d <= 60)


if __name__ == "__main__":
    unittest.main()
