--!strict
-- Plugin entry point. Studio runs this Script when the plugin loads.
-- `plugin` is a global that Studio provides only to plugin scripts.

local Core = require(script.Core)

local PLUGIN_NAME = "Studio Plugin"

local toolbar = plugin:CreateToolbar(PLUGIN_NAME)
local button = toolbar:CreateButton(
	"Open",
	"Open " .. PLUGIN_NAME,
	"rbxasset://textures/StudioToolbox/AssetPreview/more.png"
)
button.ClickableWhenViewportHidden = true

local widgetInfo = DockWidgetPluginGuiInfo.new(
	Enum.InitialDockState.Right,
	false, -- start hidden
	false, -- don't override saved state
	320,
	240,
	240,
	160
)

local widget = plugin:CreateDockWidgetPluginGuiAsync("StudioPluginMain", widgetInfo)
widget.Title = PLUGIN_NAME

local label = Instance.new("TextLabel")
label.Size = UDim2.fromScale(1, 1)
label.BackgroundTransparency = 1
label.TextWrapped = true
label.Text = Core.greeting(PLUGIN_NAME)
label.Parent = widget

button.Click:Connect(function()
	widget.Enabled = not widget.Enabled
end)

widget:GetPropertyChangedSignal("Enabled"):Connect(function()
	button:SetActive(widget.Enabled)
end)
