package billing_policy

import "core:testing"

// Source: tests/fixtures/valid_billing_policy.tdd:11
@(test)
test_grandfathers_loyal_customers_onto_the_pro_cap :: proc(t: ^testing.T) {
    // Input: {'account': {'plan': 'legacy', 'yearsActive': 7}, 'usage'...
    input := {account = {plan = "legacy", years_active = 7}, usage = {projects = 18, seats = 4}}
    result := quoteSubscription(input)

    // Expected: {'tier': 'pro', 'monthlyUsd': 49, 'requiresReview': False}
    testing.expect_value(t, result.tier, "pro")
    testing.expect_value(t, result.monthly_usd, 49)
    testing.expect_value(t, result.requires_review, false)
}

// Source: tests/fixtures/valid_billing_policy.tdd:25
@(test)
test_flags_enterprise_usage_before_charging :: proc(t: ^testing.T) {
    // Input: {'account': {'plan': 'team', 'yearsActive': 1}, 'usage': ...
    input := {account = {plan = "team", years_active = 1}, usage = {projects = 91, seats = 42}}
    result := quoteSubscription(input)

    // Expected: {'tier': 'enterprise', 'monthlyUsd': None, 'requiresRevie...
    testing.expect_value(t, result.tier, "enterprise")
    testing.expect_value(t, result.monthly_usd, nil)
    testing.expect_value(t, result.requires_review, true)
    testing.expect_value(t, result.reason, "seat_count")
}
