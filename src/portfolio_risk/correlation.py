"""Factor común gaussiano para incumplimientos a un horizonte fijo.

Con M y epsilon normales estándar independientes se construye
Z_i = sqrt(rho_i) * M + sqrt(1 - rho_i) * epsilon_i.
La correlación entre dos variables latentes es sqrt(rho_i * rho_j).
El evento de default se evalúa contra el cuantil normal de la PD anual.
"""

import numpy as np
from numpy.typing import NDArray


def combinar_factores(
    comun: NDArray[np.float64],
    individuales: NDArray[np.float64],
    carga_comun: NDArray[np.float64],
    carga_individual: NDArray[np.float64],
) -> NDArray[np.float64]:
    """Una fila por simulación, una columna por deudor; comun tiene una columna."""
    return comun * carga_comun + individuales * carga_individual
