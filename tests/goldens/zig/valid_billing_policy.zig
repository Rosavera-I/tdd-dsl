const std = @import("std");
const billing_policy = @import("billing_policy");

// Source: tests/fixtures/valid_billing_policy.tdd:11
test "grandfathers loyal customers onto the pro cap" {
    // Input: {'account': {'plan': 'legacy', 'yearsActive': 7}, 'usage'...
    const input = .{ .account = .{ .plan = "legacy", .yearsActive = 7 }, .usage = .{ .projects = 18, .seats = 4 } };
    const result = billing_policy.quoteSubscription(input);

    // Expected: {'tier': 'pro', 'monthlyUsd': 49, 'requiresReview': False}
    try std.testing.expectEqualStrings("pro", result.tier);
    try std.testing.expectEqual(49, result.monthlyUsd);
    try std.testing.expectEqual(false, result.requiresReview);
}

// Source: tests/fixtures/valid_billing_policy.tdd:25
test "flags enterprise usage before charging" {
    // Input: {'account': {'plan': 'team', 'yearsActive': 1}, 'usage': ...
    const input = .{ .account = .{ .plan = "team", .yearsActive = 1 }, .usage = .{ .projects = 91, .seats = 42 } };
    const result = billing_policy.quoteSubscription(input);

    // Expected: {'tier': 'enterprise', 'monthlyUsd': None, 'requiresRevie...
    try std.testing.expectEqualStrings("enterprise", result.tier);
    try std.testing.expectEqual(null, result.monthlyUsd);
    try std.testing.expectEqual(true, result.requiresReview);
    try std.testing.expectEqualStrings("seat_count", result.reason);
}
