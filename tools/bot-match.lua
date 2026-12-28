-- Measures computer players for tools/bot-match.py. The header it is given defines Bots and LastTick.
Stats, Watched, Built = {}, {}, {}
Naval = { ss = true, ezs80 = true, dd = true, ezaegis = true, ca = true, lst = true, ezsea = true, ezmagura = true }

function Tick0(name)
	return { name = name, produced = 0, attack = nil, raided = nil, waves = {}, hits = {}, samples = 0, idle = 0,
		rich = 0, captured = 0, yards = 0, out = nil, kinds = {} }
end

function Add(list, key, amount) list[key] = (list[key] or 0) + (amount or 1) end

function Watch(actor)
	Trigger.OnDamaged(actor, function(self, attacker, damage)
		if damage <= 0 then return end
		-- A drone that has blown itself up is gone, but may still know its owner.
		local known, owner = pcall(function() return attacker.Owner.InternalName end)
		local building = known and not attacker.IsDead and attacker.HasProperty("StartBuildingRepairs")
		if not known or owner == self.Owner.InternalName or building then return end
		local by, victim = Stats[owner], Stats[self.Owner.InternalName]
		if not by then return end
		local now = DateTime.GameTime
		by.attack = by.attack or now
		by.waves[math.floor(now / 750)] = true
		Add(by.hits, self.Owner.InternalName)
		if victim then victim.raided = victim.raided or now end
	end)
end

function Size(list) local n = 0 for _ in pairs(list) do n = n + 1 end return n end

function Line(list)
	local keys, out = {}, {}
	for key in pairs(list) do keys[#keys + 1] = key end
	table.sort(keys)
	for i, key in ipairs(keys) do out[i] = key .. ":" .. list[key] end
	return table.concat(out, ",")
end

function Report(player, s)
	local has, ships = {}, {}
	for _, a in ipairs(player.GetActors()) do
		if Neutral[a.Type] or a.HasProperty("StartBuildingRepairs") then Add(has, a.Type) end
		if Naval[a.Type] then ships[#ships + 1] = a.Type .. "@" .. a.Location.X .. "," .. a.Location.Y end
	end
	print(string.format("MATCH %s|%s|tick=%d|attack=%s|raided=%s|waves=%d|produced=%d|idle=%d|rich=%d|captured=%d|yards=%d|kills=%d|losses=%d|razed=%d|out=%s|hits=%s|has=%s|built=%s|ships=%s",
		s.name, player.Faction, DateTime.GameTime, tostring(s.attack), tostring(s.raided), Size(s.waves), s.produced,
		math.floor(s.idle / math.max(1, s.samples)), math.floor(100 * s.rich / math.max(1, s.samples)), s.captured, s.yards,
		player.KillsCost, player.DeathsCost, player.BuildingsKilled, tostring(s.out), Line(s.hits), Line(has), Line(s.kinds), table.concat(ships, ";")))
end

function SampleBot(name, last)
	local now = DateTime.GameTime
	local player, s = Player.GetPlayer(name), Stats[name]
	local yards, buildings = 0, 0
	for _, a in ipairs(player.GetActors()) do
		if Neutral[a.Type] and not Built[tostring(a) .. name] then
			Built[tostring(a) .. name] = true
			s.captured = s.captured + 1
		end
		if a.HasProperty("StartBuildingRepairs") then
			buildings = buildings + 1
			if a.Type == "fact" then yards = yards + 1 end
			local key = tostring(a)
			if not Watched[key] then Watched[key] = true Watch(a) end
		end
	end
	s.yards = math.max(s.yards, yards)
	if not s.out then
		if now > 1000 and buildings == 0 then s.out = now end
		local cash = player.Cash + player.Resources
		if now > 1500 then
			s.samples, s.idle = s.samples + 1, s.idle + cash
			if cash > 5000 then s.rich = s.rich + 1 end
		end
	end
	if last or now % 5000 < 250 then Report(player, s) end
end

function Sample()
	local last, alive = DateTime.GameTime + 250 > LastTick, 0
	for _, name in ipairs(Bots) do
		if not Stats[name].out then alive = alive + 1 end
	end
	last = last or alive <= 1
	-- One computer player per tick: the counting itself would otherwise be the longest tick.
	for i, name in ipairs(Bots) do
		if last then SampleBot(name, last) else Trigger.AfterDelay(5 * i, function() SampleBot(name, false) end) end
	end
	if last then
		print("MATCH END")
		-- The only way from a script to end a match at once, so that the engine writes its samples.
		if Bench then error("benchmark done") end
	else
		Trigger.AfterDelay(250, Sample)
	end
end

-- --armies: the load of ten people late in a match, without the computer players' own thinking.
local Base = { "fact", "proc", "proc", "weap", "weap", "tent", "dome", "atek", "fix", "afld", "ezhub", "powr", "powr",
	"powr", "powr", "powr", "powr", "gun", "gun", "sam", "sam", "pbox", "pbox", "ezcycmd" }
local Army = { "ezmbt", "ezmbt", "ezifv", "e1", "e1", "e3", "arty", "ftrk", "ezswarm", "ezmbt" }

function Settle(i)
	local player, x, y = Player.GetPlayer(Bots[i]), Starts[i][1], Starts[i][2]
	for n, kind in ipairs(Base) do
		Actor.Create(kind, true, { Owner = player, Location = CPos.New(x - 12 + 5 * ((n - 1) % 5), y - 10 + 5 * math.floor((n - 1) / 5)) })
	end
	for n = 1, 4 do Actor.Create("harv", true, { Owner = player, Location = CPos.New(x - 12 + n, y + 15) }) end
	player.Cash = 20000
	local units, turn = {}, 0
	local function command()
		for n = 1, Armies do
			if not units[n] or units[n].IsDead then
				units[n] = Actor.Create(Army[n % #Army + 1], true, { Owner = player, Location = CPos.New(x - 15 + n % 30, y + 16 + math.floor(n / 30)) })
			end
		end
		turn = turn + 1
		local goal = Starts[(i + turn) % #Starts + 1]
		local first = turn * 20 % Armies
		for n = first + 1, math.min(first + 20, Armies) do
			units[n].Stop()
			units[n].AttackMove(CPos.New(goal[1], goal[2]), 3)
		end
		Trigger.AfterDelay(333, command)
	end
	Trigger.AfterDelay(20 + 33 * i, command)
end

-- --tour: scroll between the bases, as a player watching the match does. A minute of game time per leg.
function TourCamera(step)
	local from, to = Starts[step % #Starts + 1], Starts[(step + 1) % #Starts + 1]
	local legs = 1500
	local function move(t)
		local x = from[1] + (to[1] - from[1]) * math.min(t, 500) / 500
		local y = from[2] + (to[2] - from[2]) * math.min(t, 500) / 500
		Camera.Position = WPos.New(math.floor(x * 1024), math.floor(y * 1024), 0)
		if t < legs then Trigger.AfterDelay(1, function() move(t + 1) end) else TourCamera(step + 1) end
	end
	move(0)
end

local MapLoaded = WorldLoaded
WorldLoaded = function()
	if MapLoaded then MapLoaded() end
	if Armies > 0 then
		for i = 1, #Bots do Settle(i) end
	end
	Neutral = {}
	for _, kind in ipairs({ "oilb", "ezbank", "ezport", "exchange", "capital", "airport", "hosp", "miss", "bio", "fcom" }) do Neutral[kind] = true end
	for _, name in ipairs(Bots) do Stats[name] = Tick0(name) end
	Trigger.OnAnyProduction(function(_, unit)
		local s = Stats[unit.Owner.InternalName]
		if s then s.produced = s.produced + 1 Add(s.kinds, unit.Type) end
	end)
	Trigger.AfterDelay(250, Sample)
	if Tour then TourCamera(0) end
end
