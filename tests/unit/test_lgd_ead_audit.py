from unittest import TestCase

import pandas as pd

from credit_risk.lgd_ead_audit import auditar


class TestAuditoria(TestCase):
    def setUp(self):
        self.datos = pd.DataFrame({
            "id": ["1", "2", "3", "4"], "anio_fondeo": [2010]*4, "castigado": [1,1,1,0],
            "recoveries": [0, None, 20, 100], "collection_recovery_fee": [0, 8, 21, 0],
            "funded_amnt": [50, 30, 40, 25], "total_rec_prncp": [40, 31, None, 10],
            "out_prncp": [0, None, "error", 0], "last_pymnt_d": ["Jun-2010", None, "?", None],
            "settlement_date": [None]*4,
        })

    def test_concilia_solo_castigos_y_pares_completos(self):
        _, r = auditar(self.datos)
        self.assertEqual(r.loc[0, "castigados"], 3)
        self.assertEqual(r.loc[0, "pares_recupero_comision"], 2)
        self.assertEqual(r.loc[0, "comision_mayor_que_recupero"], 1)
        self.assertEqual(r.loc[0, "principal_por_diferencia_negativo"], 1)

    def test_distingue_cero_ausente_e_invalido(self):
        c, _ = auditar(self.datos)
        c = c.set_index("campo")
        for campo in ["out_prncp", "last_pymnt_d"]:
            self.assertEqual(c.loc[campo, ["presentes", "ausentes", "invalidos"]].tolist(), [1, 1, 1])
        self.assertEqual(c.loc["out_prncp", "ceros"], 1)

    def test_frena_ante_id_repetido(self):
        self.datos.loc[1, "id"] = "1"
        with self.assertRaises(ValueError):
            auditar(self.datos)
