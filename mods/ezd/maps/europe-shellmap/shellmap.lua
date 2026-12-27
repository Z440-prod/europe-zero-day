-- The battle behind the main menu: both sides keep sending columns at the middle.
local Waves =
{
	West = { "ezleopard", "ezmbt", "ezcv90", "ezmbt", "e1", "e1", "e3" },
	East = { "ezmbt", "ezmbt", "ezborsuk", "ezmbt", "e1", "e1", "e3" }
}

local Limit = 18
local Angle = 0
local Centre

local function Send(name, from)
	local owner = Player.GetPlayer(name)
	local alive = Utils.Where(owner.GetActors(), function(a) return a.HasProperty("AttackMove") end)
	if #alive >= Limit then
		return
	end

	Utils.Do(Waves[name], function(kind)
		local unit = Actor.Create(kind, true, { Owner = owner, Location = from })
		unit.AttackMove(Battle.Location, 2)
		Trigger.OnIdle(unit, function(u)
			if u.IsInWorld then
				u.AttackMove(Battle.Location, 4)
			end
		end)
	end)
end

local function SendBoth(round)
	Send("West", round % 2 == 0 and West1.Location or West2.Location)
	Send("East", round % 2 == 0 and East1.Location or East2.Location)
	Trigger.AfterDelay(DateTime.Seconds(8), function() SendBoth(round + 1) end)
end

Tick = function()
	Angle = (Angle + 1) % 3600
	local turn = Angle * math.pi / 1800
	Camera.Position = WPos.New(Centre.X + math.floor(7168 * math.cos(turn)), Centre.Y + math.floor(3072 * math.sin(turn)), 0)
end

WorldLoaded = function()
	Centre = Battle.CenterPosition
	SendBoth(0)
end
