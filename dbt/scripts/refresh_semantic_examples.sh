#!/usr/bin/env bash
# Runs the example MetricFlow queries shown in docs/semantic_model.html and saves them to target/mf_examples/.
# Needs `mf` (pip install dbt-metricflow, ideally in its own venv) and a current `dbt parse`.
set -euo pipefail
cd "$(dirname "$0")/.."
export DBT_PROFILES_DIR="${DBT_PROFILES_DIR:-$HOME/.dbt}"
out=target/mf_examples; mkdir -p "$out"
# Each query gets 180 s and one retry: a stalled BigQuery client call must not hang the pipeline.
run_mf() { perl -e 'alarm shift; exec @ARGV' 180 mf query "$@"; }
q() { local name=$1; shift
      run_mf "$@" --csv "$out/$name.csv" >/dev/null 2>&1 || { echo "retry: $name"; run_mf "$@" --csv "$out/$name.csv" >/dev/null; }
      echo "ok: $name"; }
q pnl_year   --metrics orders,net_revenue,gross_profit,contribution_before_marketing,marketing_cost,contribution_after_marketing,gross_margin_pct,contribution_margin_after_marketing_pct,average_order_value --group-by metric_time__year --order metric_time__year
q pnl_total  --metrics orders,new_customers,booked_net_merchandise,net_revenue,gross_profit,contribution_before_marketing,marketing_cost,contribution_after_marketing,contribution_margin_before_marketing_pct,contribution_margin_after_marketing_pct,average_order_value,customer_acquisition_cost,return_order_rate,revenue_return_rate
q category   --metrics item_net_revenue,units_sold,item_contribution_margin_after_marketing_pct,unit_return_rate --group-by product__category_name --order product__category_name
q channel    --metrics marketing_spend,roas_last_touch,contribution_roas_last_touch,booked_roas_last_touch,cost_per_click --group-by campaign__channel_name --order -marketing_spend
q acq        --metrics new_customers,customer_acquisition_cost,average_order_value --group-by customer__initial_channel_name --order -new_customers
q funnel     --metrics sessions,add_to_cart_rate,checkout_rate,checkout_completion_rate,session_conversion_rate --group-by session__device
q experiment --metrics assignments,experiment_outcome_per_customer,experiment_conversion_rate,experiment_return_adjusted_outcome_per_customer --group-by assignment__variant
q plan       --metrics actual_net_merchandise_revenue,plan_net_merchandise_revenue_to_date,plan_attainment,net_merchandise_revenue_variance --group-by metric_time__year --order metric_time__year
q stock      --metrics stock_value,stockout_rate --group-by metric_time__year --order metric_time__year
q crm        --metrics email_open_rate,email_click_rate,emails_sent_without_opt_in,repeat_customer_rate
q b2b        --metrics b2b_net_revenue,b2b_contribution,open_weighted_pipeline,b2b_win_rate
q delivery   --metrics shipments,on_time_delivery_rate,average_transit_days,average_order_to_ship_days,fulfillment_cost_per_parcel --group-by shipment__carrier
q payments   --metrics payment_attempts,payment_failure_rate,first_attempt_failure_rate,payment_recovery_rate
q pay_reason --metrics failed_payment_attempts --group-by payment_attempt__failure_reason --order -failed_payment_attempts
q carts      --metrics carts,cart_abandonment_rate,abandoned_cart_value --group-by cart__cart_is_known_customer
q promos     --metrics units_sold,item_discount,item_supplier_funding,supplier_funding_coverage --group-by promotion__promotion_type
q supply     --metrics replenishments,average_replenishment_lead_time,received_units --group-by product__supplier__supplier_name --order -replenishments
q consent    --metrics initial_opt_in_rate,email_opt_outs
q b2b_ops    --metrics b2b_quote_stock_eligibility_rate,b2b_quote_expected_margin_pct,b2b_activity_block_rate
