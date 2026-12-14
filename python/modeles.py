"""Deux autres classifieurs pour l'étape 12 : HMM-GMM (traduit du mini-projet) et petit réseau de neurones.

HMM-GMM (hmmGMMEntrainer.m, hmmGMMReconnaitre.m, hmmViterbiLog.m) : un HMM gauche-droite par
commande, un mélange de gaussiennes (covariances diagonales) par état, appris par entraînement de
Viterbi : découpage uniforme, un GMM par état, réalignement par Viterbi, et on recommence.
Reconnaissance : la commande dont le HMM donne le meilleur score de Viterbi.

Réseau de neurones (MLP) : un mot n'a pas toujours le même nombre de trames ; on ramène ses
39 caractéristiques à 20 trames par interpolation (780 valeurs), puis un réseau à une couche cachée.

Réglages fixés à l'avance (pas choisis sur le test) : HMM 6 états et 4 gaussiennes, comme le
mini-projet ; MLP 64 neurones cachés, régularisation 0,01.
"""
import numpy as np
from numba import njit
from sklearn.mixture import GaussianMixture
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from config import CFG

HMM_ETATS, HMM_GAUSS, HMM_ITER = 6, 4, 8
MLP_TRAMES, MLP_CACHES = 20, 64


# ------------------------------------------------------------------ HMM-GMM
@njit(cache=True)
def viterbi_log(logB, logA, logPi):
    """Viterbi en logarithme. logB : N x T. Renvoie (score, chemin). Fin dans le dernier état si possible."""
    N, T = logB.shape
    delta = np.full((N, T), -np.inf)
    psi = np.zeros((N, T), dtype=np.int64)
    delta[:, 0] = logPi + logB[:, 0]
    for t in range(1, T):
        for j in range(N):
            meilleur, arg = -np.inf, 0
            for i in range(N):
                v = delta[i, t - 1] + logA[i, j]
                if v > meilleur:
                    meilleur, arg = v, i
            delta[j, t] = meilleur + logB[j, t]
            psi[j, t] = arg
    fin = N - 1 if np.isfinite(delta[N - 1, T - 1]) else int(np.argmax(delta[:, T - 1]))
    chemin = np.zeros(T, dtype=np.int64)
    chemin[T - 1] = fin
    for t in range(T - 2, -1, -1):
        chemin[t] = psi[chemin[t + 1], t + 1]
    return delta[fin, T - 1], chemin


def _log_emissions(gms, F):
    return np.array([g.score_samples(F) for g in gms])        # N x T


class HMMGMM:
    def __init__(self, n_etats=HMM_ETATS, n_gauss=HMM_GAUSS, iterations=HMM_ITER):
        self.n_etats, self.n_gauss, self.iterations = n_etats, n_gauss, iterations

    def fit(self, Fs, etiquettes):
        N = self.n_etats
        self.logPi = np.log(np.r_[1.0, np.zeros(N - 1)] + 1e-300)
        self.classes, self.gms, self.logA = sorted(set(etiquettes)), {}, {}
        for c in self.classes:
            ex = [F for F, e in zip(Fs, etiquettes) if e == c]
            etats = [np.minimum(np.arange(len(F)) * N // len(F), N - 1) for F in ex]   # découpage uniforme
            for _ in range(self.iterations):
                X, E = np.vstack(ex), np.concatenate(etats)
                gms = [GaussianMixture(self.n_gauss, covariance_type="diag", reg_covar=1e-3,
                                       max_iter=200, random_state=CFG.graine).fit(X[E == j]) for j in range(N)]
                reste, total = np.zeros(N), np.zeros(N)
                for e in etats:
                    for j in range(N):
                        total[j] += np.sum(e[:-1] == j)
                        reste[j] += np.sum((e[:-1] == j) & (e[1:] == j))
                aii = (reste + 1) / (total + 2)
                A = np.diag(aii) + np.diag(1 - aii[:-1], 1)
                A[-1, -1] = 1
                with np.errstate(divide="ignore"):
                    logA = np.log(A)
                etats = [viterbi_log(_log_emissions(gms, F), logA, self.logPi)[1] for F in ex]
            self.gms[c], self.logA[c] = gms, logA
        return self

    def scores(self, F):
        return np.array([viterbi_log(_log_emissions(self.gms[c], F), self.logA[c], self.logPi)[0]
                         for c in self.classes])

    def predict_one(self, F):
        return self.classes[int(np.argmax(self.scores(F)))]

    def n_parametres(self):
        D = 39
        par_etat = self.n_gauss * (1 + 2 * D)                   # poids, moyennes, variances
        return len(self.classes) * (self.n_etats * par_etat + self.n_etats)


# ------------------------------------------------------------------ MLP
def taille_fixe(F, n=MLP_TRAMES):
    """Ramène F (T x 39) à n trames par interpolation linéaire, puis l'aplatit (n x 39 valeurs)."""
    t = np.linspace(0, len(F) - 1, n)
    return np.column_stack([np.interp(t, np.arange(len(F)), F[:, k]) for k in range(F.shape[1])]).ravel()


class ReseauNeurones:
    def fit(self, Fs, etiquettes):
        self.modele = make_pipeline(
            StandardScaler(),
            MLPClassifier(hidden_layer_sizes=(MLP_CACHES,), alpha=1e-2, max_iter=1000, random_state=CFG.graine))
        self.modele.fit(np.array([taille_fixe(F) for F in Fs]), etiquettes)
        return self

    def predict_one(self, F):
        return self.modele.predict(taille_fixe(F)[None, :])[0]

    def n_parametres(self):
        mlp = self.modele[-1]
        return sum(w.size for w in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)
