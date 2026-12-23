--!strict
-- Runs on Linux with `lune run tests/run`. No Studio needed.
-- Only covers code under src/Core, which must not use Studio-only APIs.

local Core = require("../src/Core")

local failures = 0
local passed = 0

local function check(name: string, condition: boolean)
	if condition then
		passed += 1
	else
		failures += 1
		print("FAIL: " .. name)
	end
end

check("greeting names the plugin", Core.greeting("Test") == "Test is loaded.")

print(string.format("%d passed, %d failed", passed, failures))
if failures > 0 then
	error("tests failed")
end
