const std = @import("std");
const calculator = @import("calculator");

// Source: tests/fixtures/valid_minimal.tdd:12
test "adds two numbers" {
    // Input: {'a': 2, 'b': 3}
    const input = .{ .a = 2, .b = 3 };
    const result = calculator.add(input);

    try std.testing.expectEqual(5, result);
}
