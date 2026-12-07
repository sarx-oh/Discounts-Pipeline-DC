# Job orchestration

The real review pipeline was executed through triggered pipeline updates, not a new scheduled job. `incremental_job.json` preserves the reference batch-job definition; it is not the orchestration for the review app. No daily schedule is enabled or invented for this release. Use the JSON pipeline configuration and documented triggered update procedure in [setup](../../docs/SETUP.md).
