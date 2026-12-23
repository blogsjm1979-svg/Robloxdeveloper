--!strict
-- Plain logic with no Studio-only APIs, so it can be tested on Linux with Lune.

local Core = {}

function Core.greeting(pluginName: string): string
	return pluginName .. " is loaded."
end

return Core
