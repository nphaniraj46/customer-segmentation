"""Compare candidate partitions in the same PCA space."""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .data import FEATURES


@dataclass
class Comparison:
    coordinates: np.ndarray
    variance: np.ndarray
    scores: pd.DataFrame
    assignments: dict

    @property
    def best(self):
        return int(self.scores["Silhouette"].idxmax())


def compare(rows):
    # Damp large purchases before giving each feature equal weight.
    scaled = StandardScaler().fit_transform(np.log1p(rows[FEATURES]))
    pca = PCA(svd_solver="full")
    projected = pca.fit_transform(scaled)
    variance = pca.explained_variance_ratio_
    width = max(2, int(np.searchsorted(variance.cumsum(), 0.90)) + 1)
    coords = projected[:, :width]
    limit = min(8, len(np.unique(coords.round(10), axis=0)) - 1)
    scores, assignments = [], {}
    with threadpool_limits(limits=1):
        for k in range(2, limit + 1):
            labels = KMeans(n_clusters=k, random_state=42, n_init=20).fit_predict(coords)
            if len(set(labels)) != k:
                continue
            scores.append([k, silhouette_score(coords, labels),
                           davies_bouldin_score(coords, labels),
                           calinski_harabasz_score(coords, labels)])
            assignments[k] = labels
    if not scores:
        raise ValueError("Too little variation after PCA. Try a more diverse customer sample.")
    table = pd.DataFrame(scores, columns=["Groups", "Silhouette", "Davies-Bouldin",
                                          "Calinski-Harabasz"]).set_index("Groups")
    return Comparison(coords, variance, table, assignments)
