

# ===== init 1 lần =====
def get_teds():
    from table_recognition_metric import TEDS
    return TEDS()

from functools import lru_cache
get_teds = lru_cache(maxsize=1)(get_teds)


def evaluate(gt_html, pred_html):
    """
    Tính TEDS cho 1 cặp bảng
    """
    if gt_html is None or pred_html is None:
        return 0.0

    scorer = get_teds()
    try:
        score = scorer(pred_html, gt_html)
    except Exception as e:
        print("Error in evaluate:", e)
        return 0.0

    return score


def evaluate_all(gt_list, pred_list):
    """
    Tính TEDS cho toàn bộ dataset

    Args:
        gt_list: list HTML ground truth
        pred_list: list HTML prediction

    Returns:
        dict chứa các metric
    """

    import numpy as np
    if not gt_list:
        raise ValueError("No table pairs to evaluate")
    assert len(gt_list) == len(pred_list), "GT và Pred phải cùng số lượng"

    scores = []

    for i in range(len(gt_list)):
        score = evaluate(gt_list[i], pred_list[i])
        scores.append(score)

    scores = np.array(scores)

    results = {
        "mean": float(scores.mean()),
        "median": float(np.median(scores)),
        "min": float(scores.min()),
        "max": float(scores.max()),
        "perfect_ratio": float((scores == 1.0).mean()),
        "low_score_ratio": float((scores <= 0.5).mean()),
        "num_samples": len(scores)
    }

    return results

