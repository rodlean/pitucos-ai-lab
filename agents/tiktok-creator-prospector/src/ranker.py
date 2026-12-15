import math

from src.schemas import CreatorEvaluation, CreatorRawProfile, RankedCreatorRecord


def rank_and_batch_creators(
    evaluated_items: list[tuple[CreatorRawProfile, CreatorEvaluation]],
    weekly_quota: int = 50,
    include_rejected: bool = False,
) -> tuple[list[RankedCreatorRecord], list[list[RankedCreatorRecord]]]:
    """
    Ordena criadores avaliados por prioridade e fatia os aprovados em lotes
    de tamanho weekly_quota (ex.: até 50 por semana).
    """
    if weekly_quota < 1:
        raise ValueError("weekly_quota deve ser maior ou igual a 1.")

    candidates = [
        (profile, evaluation)
        for profile, evaluation in evaluated_items
        if include_rejected or evaluation.approved
    ]

    # Critério de ordenação:
    # 1) Aprovados primeiro
    # 2) overall_score maior primeiro
    # 3) natural_fit_score e dog_fit_score como desempate
    # 4) seguidores como desempate final
    sorted_candidates = sorted(
        candidates,
        key=lambda pair: (
            1 if pair[1].approved else 0,
            pair[1].overall_score,
            pair[1].natural_fit_score,
            pair[1].dog_fit_score,
            pair[0].followers_count or 0,
        ),
        reverse=True,
    )

    ranked_records: list[RankedCreatorRecord] = []
    batches: list[list[RankedCreatorRecord]] = []

    approved_index = 0
    for idx, (profile, evaluation) in enumerate(sorted_candidates, start=1):
        selected = False
        batch_num: int | None = None

        if evaluation.approved:
            batch_num = (approved_index // weekly_quota) + 1
            selected = batch_num == 1
            approved_index += 1

        record = RankedCreatorRecord(
            profile=profile,
            evaluation=evaluation,
            rank_position=idx,
            selected_for_quota=selected,
            batch_index=batch_num,
        )
        ranked_records.append(record)

    approved_only = [r for r in ranked_records if r.evaluation.approved]
    total_batches = math.ceil(len(approved_only) / weekly_quota) if approved_only else 0
    for b in range(1, total_batches + 1):
        batches.append([r for r in approved_only if r.batch_index == b])

    return ranked_records, batches
