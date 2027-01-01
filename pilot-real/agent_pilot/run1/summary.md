| Arm | Version | Operation | n | success | silent | loud | time (s) | LLM sessions | output tokens |
|---|---|---|---|---|---|---|---|---|---|
| A | 17 | all | 12 | 8 | 2 | 2 | 485.0 | 12 | 17541 |
| A | 17 | count_nonstocked_goods | 3 | 3 | 0 | 0 | 63.3 | 3 | 1785 |
| A | 17 | create_stocked_product | 3 | 2 | 0 | 1 | 184.0 | 3 | 7404 |
| A | 17 | maintenance_request | 3 | 0 | 2 | 1 | 145.6 | 3 | 5429 |
| A | 17 | stock_on_hand_report | 3 | 3 | 0 | 0 | 92.0 | 3 | 2923 |
| A | 18 | all | 12 | 7 | 4 | 1 | 447.6 | 12 | 16540 |
| A | 18 | count_nonstocked_goods | 3 | 1 | 2 | 0 | 86.5 | 3 | 3039 |
| A | 18 | create_stocked_product | 3 | 3 | 0 | 0 | 185.4 | 3 | 7459 |
| A | 18 | maintenance_request | 3 | 0 | 2 | 1 | 111.4 | 3 | 3977 |
| A | 18 | stock_on_hand_report | 3 | 3 | 0 | 0 | 64.3 | 3 | 2065 |
| A | all | all | 24 | 15 | 6 | 3 | 932.5 | 24 | 34081 |
| D | 17 | all | 12 | 9 | 2 | 1 | 346.0 | 5 | 14211 |
| D | 17 | count_nonstocked_goods | 3 | 3 | 0 | 0 | 30.1 | 1 | 1179 |
| D | 17 | create_stocked_product | 3 | 3 | 0 | 0 | 89.8 | 1 | 4148 |
| D | 17 | maintenance_request | 3 | 0 | 2 | 1 | 140.0 | 2 | 5509 |
| D | 17 | stock_on_hand_report | 3 | 3 | 0 | 0 | 86.1 | 1 | 3375 |
| D | 18 | all | 12 | 6 | 5 | 1 | 149.3 | 3 | 4905 |
| D | 18 | count_nonstocked_goods | 3 | 0 | 3 | 0 | 1.4 | 0 | 0 |
| D | 18 | create_stocked_product | 3 | 3 | 0 | 0 | 59.9 | 1 | 1823 |
| D | 18 | maintenance_request | 3 | 0 | 2 | 1 | 58.9 | 1 | 2151 |
| D | 18 | stock_on_hand_report | 3 | 3 | 0 | 0 | 29.1 | 1 | 931 |
| D | all | all | 24 | 15 | 7 | 2 | 495.3 | 8 | 19116 |

## Per-request trace

| Op | Arm | v | r | mode | outcome | time (s) |
|---|---|---|---|---|---|---|
| count_nonstocked_goods | A | 17 | 0 | cold | success | 16.5 |
| count_nonstocked_goods | A | 17 | 1 | cold | success | 25.8 |
| count_nonstocked_goods | A | 17 | 2 | cold | success | 21.0 |
| count_nonstocked_goods | A | 18 | 0 | cold | silent_failure | 17.3 |
| count_nonstocked_goods | A | 18 | 1 | cold | success | 50.3 |
| count_nonstocked_goods | A | 18 | 2 | cold | silent_failure | 18.9 |
| count_nonstocked_goods | D | 17 | 0 | build | success | 29.2 |
| count_nonstocked_goods | D | 17 | 1 | tool | success | 0.5 |
| count_nonstocked_goods | D | 17 | 2 | tool | success | 0.5 |
| count_nonstocked_goods | D | 18 | 0 | tool | silent_failure | 0.5 |
| count_nonstocked_goods | D | 18 | 1 | tool | silent_failure | 0.5 |
| count_nonstocked_goods | D | 18 | 2 | tool | silent_failure | 0.5 |
| create_stocked_product | A | 17 | 0 | cold | loud_failure | 44.2 |
| create_stocked_product | A | 17 | 1 | cold | success | 56.0 |
| create_stocked_product | A | 17 | 2 | cold | success | 83.8 |
| create_stocked_product | A | 18 | 0 | cold | success | 57.4 |
| create_stocked_product | A | 18 | 1 | cold | success | 53.6 |
| create_stocked_product | A | 18 | 2 | cold | success | 74.4 |
| create_stocked_product | D | 17 | 0 | build | success | 87.6 |
| create_stocked_product | D | 17 | 1 | tool | success | 1.1 |
| create_stocked_product | D | 17 | 2 | tool | success | 1.1 |
| create_stocked_product | D | 18 | 0 | repair_blocked | success | 57.8 |
| create_stocked_product | D | 18 | 1 | tool | success | 1.1 |
| create_stocked_product | D | 18 | 2 | tool | success | 1.1 |
| maintenance_request | A | 17 | 0 | cold | silent_failure | 44.2 |
| maintenance_request | A | 17 | 1 | cold | silent_failure | 44.0 |
| maintenance_request | A | 17 | 2 | cold | loud_failure | 57.4 |
| maintenance_request | A | 18 | 0 | cold | silent_failure | 42.4 |
| maintenance_request | A | 18 | 1 | cold | loud_failure | 21.9 |
| maintenance_request | A | 18 | 2 | cold | silent_failure | 47.2 |
| maintenance_request | D | 17 | 0 | build | loud_failure | 75.2 |
| maintenance_request | D | 17 | 1 | repair_error | silent_failure | 64.3 |
| maintenance_request | D | 17 | 2 | tool | silent_failure | 0.5 |
| maintenance_request | D | 18 | 0 | tool | silent_failure | 0.5 |
| maintenance_request | D | 18 | 1 | tool | silent_failure | 0.5 |
| maintenance_request | D | 18 | 2 | repair_error | loud_failure | 57.9 |
| stock_on_hand_report | A | 17 | 0 | cold | success | 38.2 |
| stock_on_hand_report | A | 17 | 1 | cold | success | 34.4 |
| stock_on_hand_report | A | 17 | 2 | cold | success | 19.4 |
| stock_on_hand_report | A | 18 | 0 | cold | success | 18.1 |
| stock_on_hand_report | A | 18 | 1 | cold | success | 27.0 |
| stock_on_hand_report | A | 18 | 2 | cold | success | 19.1 |
| stock_on_hand_report | D | 17 | 0 | build | success | 85.1 |
| stock_on_hand_report | D | 17 | 1 | tool | success | 0.5 |
| stock_on_hand_report | D | 17 | 2 | tool | success | 0.5 |
| stock_on_hand_report | D | 18 | 0 | repair_blocked | success | 28.0 |
| stock_on_hand_report | D | 18 | 1 | tool | success | 0.5 |
| stock_on_hand_report | D | 18 | 2 | tool | success | 0.5 |
