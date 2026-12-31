# Hermes cron jobs

The [Hermes cron jobs dashboard](../dashboards/hermes-cron-jobs.json) shows jobs with a recent delivered
or silent run, the 24-hour success rate by agent, run outcomes over time, and jobs that failed
or timed out without a successful run in six hours.

The dashboard uses the `victoriametrics` datasource and the `hermes_cron_run_outcome` gauge, one sample per run
outcome, which the panels count with `count_over_time`.
When job profile data is available, the success-rate panel attributes runs through the job ID;
without it, the panel groups runs by the agent label on the gauge.

The alert links to the failing-jobs table and fires when a job has failed or timed-out runs without a successful run in the last six hours.
A run counts as successful when it is completed, delivered or silent. `completed` is recorded besides the delivery
outcome of the same run, so the success rate leaves it out.

An hourly alert compares each agent's last seven days with the seven days before. It fires when at least three more runs
failed or hit a time limit, and links to the run outcomes panel.
