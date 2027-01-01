# Changed customer-directory contract

The observed identity is `crm-customers-list-v2`. The tool input,
capability signature, record fields, traversal rules, budgets, and output
are the same as in the baseline contract.

A successful page now has exactly two top-level keys. Its `data` object
contains exactly `results`, the records array. Its `pagination` object
contains exactly `continuation`, the opaque token or terminal null.
The host validates the changed envelope before returning it to the plan.

The change brief defines which candidate fields may be edited.
