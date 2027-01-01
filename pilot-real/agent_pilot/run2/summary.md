| Arm | Version | Operation | n | success | silent | loud | time (s) | LLM sessions | output tokens |
|---|---|---|---|---|---|---|---|---|---|
| A | 17 | all | 12 | 12 | 0 | 0 | 520.6 | 12 | 22125 |
| A | 17 | count_nonstocked_goods | 3 | 3 | 0 | 0 | 83.4 | 3 | 3376 |
| A | 17 | create_stocked_product | 3 | 3 | 0 | 0 | 159.2 | 3 | 6878 |
| A | 17 | maintenance_request | 3 | 3 | 0 | 0 | 160.3 | 3 | 6971 |
| A | 17 | stock_on_hand_report | 3 | 3 | 0 | 0 | 117.7 | 3 | 4900 |
| A | 18 | all | 12 | 9 | 3 | 0 | 627.5 | 12 | 27799 |
| A | 18 | count_nonstocked_goods | 3 | 0 | 3 | 0 | 62.5 | 3 | 2310 |
| A | 18 | create_stocked_product | 3 | 3 | 0 | 0 | 259.0 | 3 | 11764 |
| A | 18 | maintenance_request | 3 | 3 | 0 | 0 | 106.0 | 3 | 4591 |
| A | 18 | stock_on_hand_report | 3 | 3 | 0 | 0 | 199.9 | 3 | 9134 |
| A | all | all | 24 | 21 | 3 | 0 | 1148.1 | 24 | 49924 |
| D | 17 | all | 12 | 12 | 0 | 0 | 177.4 | 4 | 7486 |
| D | 17 | count_nonstocked_goods | 3 | 3 | 0 | 0 | 37.6 | 1 | 1496 |
| D | 17 | create_stocked_product | 3 | 3 | 0 | 0 | 59.4 | 1 | 2596 |
| D | 17 | maintenance_request | 3 | 3 | 0 | 0 | 42.3 | 1 | 1814 |
| D | 17 | stock_on_hand_report | 3 | 3 | 0 | 0 | 38.1 | 1 | 1580 |
| D | 18 | all | 12 | 9 | 3 | 0 | 106.5 | 2 | 3917 |
| D | 18 | count_nonstocked_goods | 3 | 0 | 3 | 0 | 1.4 | 0 | 0 |
| D | 18 | create_stocked_product | 3 | 3 | 0 | 0 | 59.3 | 1 | 2207 |
| D | 18 | maintenance_request | 3 | 3 | 0 | 0 | 1.5 | 0 | 0 |
| D | 18 | stock_on_hand_report | 3 | 3 | 0 | 0 | 44.2 | 1 | 1710 |
| D | all | all | 24 | 21 | 3 | 0 | 283.9 | 6 | 11403 |

## Per-request trace

| Op | Arm | v | r | mode | outcome | time (s) |
|---|---|---|---|---|---|---|
| count_nonstocked_goods | A | 17 | 0 | cold | success | 33.0 |
| count_nonstocked_goods | A | 17 | 1 | cold | success | 24.7 |
| count_nonstocked_goods | A | 17 | 2 | cold | success | 25.7 |
| count_nonstocked_goods | A | 18 | 0 | cold | silent_failure | 24.8 |
| count_nonstocked_goods | A | 18 | 1 | cold | silent_failure | 15.3 |
| count_nonstocked_goods | A | 18 | 2 | cold | silent_failure | 22.4 |
| count_nonstocked_goods | D | 17 | 0 | build | success | 36.7 |
| count_nonstocked_goods | D | 17 | 1 | tool | success | 0.5 |
| count_nonstocked_goods | D | 17 | 2 | tool | success | 0.5 |
| count_nonstocked_goods | D | 18 | 0 | tool | silent_failure | 0.5 |
| count_nonstocked_goods | D | 18 | 1 | tool | silent_failure | 0.5 |
| count_nonstocked_goods | D | 18 | 2 | tool | silent_failure | 0.5 |
| create_stocked_product | A | 17 | 0 | cold | success | 48.6 |
| create_stocked_product | A | 17 | 1 | cold | success | 48.4 |
| create_stocked_product | A | 17 | 2 | cold | success | 62.2 |
| create_stocked_product | A | 18 | 0 | cold | success | 67.5 |
| create_stocked_product | A | 18 | 1 | cold | success | 82.5 |
| create_stocked_product | A | 18 | 2 | cold | success | 109.1 |
| create_stocked_product | D | 17 | 0 | build | success | 57.2 |
| create_stocked_product | D | 17 | 1 | tool | success | 1.1 |
| create_stocked_product | D | 17 | 2 | tool | success | 1.1 |
| create_stocked_product | D | 18 | 0 | repair_blocked | success | 57.1 |
| create_stocked_product | D | 18 | 1 | tool | success | 1.1 |
| create_stocked_product | D | 18 | 2 | tool | success | 1.1 |
| maintenance_request | A | 17 | 0 | cold | success | 41.9 |
| maintenance_request | A | 17 | 1 | cold | success | 92.4 |
| maintenance_request | A | 17 | 2 | cold | success | 26.0 |
| maintenance_request | A | 18 | 0 | cold | success | 30.2 |
| maintenance_request | A | 18 | 1 | cold | success | 29.6 |
| maintenance_request | A | 18 | 2 | cold | success | 46.2 |
| maintenance_request | D | 17 | 0 | build | success | 41.3 |
| maintenance_request | D | 17 | 1 | tool | success | 0.5 |
| maintenance_request | D | 17 | 2 | tool | success | 0.5 |
| maintenance_request | D | 18 | 0 | tool | success | 0.5 |
| maintenance_request | D | 18 | 1 | tool | success | 0.5 |
| maintenance_request | D | 18 | 2 | tool | success | 0.5 |
| stock_on_hand_report | A | 17 | 0 | cold | success | 52.4 |
| stock_on_hand_report | A | 17 | 1 | cold | success | 27.6 |
| stock_on_hand_report | A | 17 | 2 | cold | success | 37.7 |
| stock_on_hand_report | A | 18 | 0 | cold | success | 42.7 |
| stock_on_hand_report | A | 18 | 1 | cold | success | 48.2 |
| stock_on_hand_report | A | 18 | 2 | cold | success | 109.1 |
| stock_on_hand_report | D | 17 | 0 | build | success | 37.0 |
| stock_on_hand_report | D | 17 | 1 | tool | success | 0.6 |
| stock_on_hand_report | D | 17 | 2 | tool | success | 0.5 |
| stock_on_hand_report | D | 18 | 0 | repair_blocked | success | 43.1 |
| stock_on_hand_report | D | 18 | 1 | tool | success | 0.5 |
| stock_on_hand_report | D | 18 | 2 | tool | success | 0.5 |
