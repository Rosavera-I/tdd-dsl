use billing_policy::*;

// Source: tests/fixtures/valid_billing_policy.tdd:11
#[test]
fn test_grandfathers_loyal_customers_onto_the_pro_cap() {
    // Input: {'account': {'plan': 'legacy', 'yearsActive': 7}, 'usage'...
    let input = vec![("account", vec![("plan", "legacy"), ("yearsActive", 7)].into_iter().collect::<std::collections::HashMap<_, _>>()), ("usage", vec![("projects", 18), ("seats", 4)].into_iter().collect::<std::collections::HashMap<_, _>>())].into_iter().collect::<std::collections::HashMap<_, _>>();
    let result = quoteSubscription(&input);
    // Expected: {'tier': 'pro', 'monthlyUsd': 49, 'requiresReview': False}
    assert_eq!("pro", result.tier);
    assert_eq!(49, result.monthly_usd);
    assert_eq!(false, result.requires_review);
}

// Source: tests/fixtures/valid_billing_policy.tdd:25
#[test]
fn test_flags_enterprise_usage_before_charging() {
    // Input: {'account': {'plan': 'team', 'yearsActive': 1}, 'usage': ...
    let input = vec![("account", vec![("plan", "team"), ("yearsActive", 1)].into_iter().collect::<std::collections::HashMap<_, _>>()), ("usage", vec![("projects", 91), ("seats", 42)].into_iter().collect::<std::collections::HashMap<_, _>>())].into_iter().collect::<std::collections::HashMap<_, _>>();
    let result = quoteSubscription(&input);
    // Expected: {'tier': 'enterprise', 'monthlyUsd': None, 'requiresRevie...
    assert_eq!("enterprise", result.tier);
    assert_eq!((), result.monthly_usd);
    assert_eq!(true, result.requires_review);
    assert_eq!("seat_count", result.reason);
}
