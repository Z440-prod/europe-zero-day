-- Europe: Zero Day, map edition: what the mod does in C#, on stock Red Alert.
-- EZD (ezd-data.lua) is generated from the mod. Everything here runs alike on every client; the only
-- thing that depends on the local player is the status text.

local MaxBandwidth, MaxTrace, RevealTime, LockoutTime = 200, 100, 750, 1500
local ShieldedAt = "ezcyfw"

local Players = {} -- combatants, in world order
local State = {} -- by internal name
local Effects = {} -- timed conditions and drone takeovers
local Hijacked, Held = {}, {} -- follow the actor across ownership changes
local Watched, Pending, Transfers, Tracked, Actions = {}, {}, {}, {}, {}

-- Actor.ToString includes its unique numeric ID, even across a change of owner.
local function id(a)
	return tonumber(string.match(tostring(a), " (%d+)"))
end

local function tell(player, text)
	Media.DisplayMessageToPlayer(player, text, "Zero Day")
end

local function owned(s, kind)
	local alive = {}
	for _, a in ipairs(s.has[kind] or {}) do
		if not a.IsDead and a.IsInWorld and a.Owner.InternalName == s.player.InternalName then alive[#alive + 1] = a end
	end

	return alive
end

local function census(s)
	s.has = {}
	for _, a in ipairs(s.player.GetActorsByTypes(Tracked)) do
		local kind = a.Type
		s.has[kind] = s.has[kind] or {}
		table.insert(s.has[kind], a)
	end
end

local function enemies(a, b)
	return a.InternalName ~= b.InternalName and not b.IsNonCombatant and not a.IsAlliedWith(b)
end

-- Countries ------------------------------------------------------------------

local function swapTanks(s, country)
	local wanted = EZD.Tanks[country] or EZD.SharedTanks[1]
	if not wanted then return end

	for i, a in ipairs(s.tanks) do
		if not a.IsDead and a.IsInWorld and a.Owner.InternalName == s.player.InternalName and a.Type ~= wanted then
			a.GrantCondition("ez-remove")
			s.tanks[i] = Actor.Create(wanted, true, { Owner = s.player, Location = a.Location })
		end
	end
end

local function setCountry(s, country)
	if s.countryToken then s.player.RevokeCondition(s.countryToken) end
	s.country = country
	s.countryToken = s.player.GrantCondition("ez-country-" .. country)
	swapTanks(s, country)
end

local function assignCountries()
	local used, homeless = {}, {}
	for _, s in ipairs(Players) do
		local home = s.player.HomeLocation
		local country = EZD.Homes[home.X .. "," .. home.Y]
		if country and not used[country] then
			used[country] = true
			s.initial = country
		else
			homeless[#homeless + 1] = s
		end
	end

	local spare = {}
	for _, c in ipairs(EZD.Countries) do
		if not used[c] then spare[#spare + 1] = c end
	end

	for _, s in ipairs(homeless) do
		if #spare == 0 then
			for i, c in ipairs(EZD.Countries) do spare[i] = c end
		end

		s.initial = table.remove(spare, Utils.RandomInteger(1, #spare + 1))
	end

	for _, s in ipairs(Players) do
		s.tanks = s.player.GetActorsByTypes(EZD.SharedTanks)
		setCountry(s, s.initial)
		if not s.player.IsBot then
			local name = EZD.Names[s.country]
			tell(s.player, "You are " .. ((string.match(name, "^United") or string.match(name, "^European")) and "the " or "") .. name .. ".")
		end
	end
end

-- Cyber warfare ---------------------------------------------------------------

local function shielded(s)
	return s.player.PowerState == "Normal" and s.player.HasPrerequisites({ "ezcyup.shield", "ez-centre-online" })
end

local function defended(s, ticks)
	if s.country == "sweden" then return math.floor(ticks * 70 / 100) end
	return ticks
end

-- Only actors that list an external condition have the property at all.
local function accepts(actor, condition)
	return actor.HasProperty("AcceptsCondition") and actor.AcceptsCondition(condition)
end

local function affect(actor, condition, ticks)
	if not accepts(actor, condition) then return false end
	local token = actor.GrantCondition(condition, ticks)
	Effects[#Effects + 1] = { victim = actor.Owner.InternalName, actor = actor, condition = condition,
		token = token, expires = DateTime.GameTime + ticks }
	return true
end

local function ransomed(actor)
	for _, e in ipairs(Effects) do
		if e.condition == "ez-ransom" and e.actor == actor and e.expires > DateTime.GameTime then return true end
	end

	return false
end

local function giveBack(e)
	Hijacked[e.id] = nil
	-- An owner who stole the drone back keeps it.
	if e.actor.IsDead or e.thief == e.victim or e.actor.Owner.InternalName ~= e.thief then return end

	-- Players who are out count as allies of those still playing, but their drones would shoot at everyone.
	local victim = State[e.victim].player
	if e.actor.Owner.IsAlliedWith(victim) then
		e.actor.Kill()
	else
		e.actor.Stop()
		e.actor.Owner = victim
	end
end

local function lift(e)
	if e.id then
		giveBack(e)
	elseif not e.actor.IsDead then
		e.actor.RevokeCondition(e.token)
	end
end

local function tickEffects()
	local kept = {}
	for _, e in ipairs(Effects) do
		if e.actor.IsDead then
			if e.id then Hijacked[e.id] = nil end
		elseif e.expires <= DateTime.GameTime then
			if e.id then giveBack(e) end
		elseif e.condition == "ez-ransom" and #Map.ActorsInCircle(e.actor.CenterPosition, WDist.New(2560), function(a)
			return a.Type == "e6" and not enemies(a.Owner, e.actor.Owner) and not a.Owner.IsNonCombatant
		end) > 0 then
			lift(e)
			tell(e.actor.Owner, "Engineer removed the ransomware.")
		else
			kept[#kept + 1] = e
		end
	end

	Effects = kept
end

local function traced(attacker, victim)
	attacker.trace = 0
	attacker.lockout = DateTime.GameTime + LockoutTime
	for _, cc in ipairs(attacker.player.GetActorsByType("ezcycmd")) do
		local camera = Actor.Create("camera", true, { Owner = victim.player, Location = cc.Location })
		Trigger.AfterDelay(RevealTime, camera.Destroy)
	end

	tell(attacker.player, "Your attack was traced: your Cyber Centre is exposed and locked.")
	tell(victim.player, "Intrusion traced: the attacker's Cyber Centre is revealed.")
end

local function addTrace(attacker, victim, amount)
	if victim.country == "sweden" then amount = math.floor(amount * 150 / 100) end
	if attacker.country == "england" then amount = math.floor(amount * 75 / 100) end
	attacker.trace = attacker.trace + amount
	if attacker.trace >= MaxTrace then traced(attacker, victim) end
end

local function purge(s)
	local kept = {}
	for _, e in ipairs(Effects) do
		-- A stolen drone counts for who lost it, a lock for who owns the building now.
		local owner = e.victim
		if not e.id and not e.actor.IsDead then owner = e.actor.Owner.InternalName end
		if owner == s.player.InternalName then lift(e) else kept[#kept + 1] = e end
	end

	Effects = kept
end

-- ActorMap includes blocked and transit-only cells, but excludes passable bibs.
local function occupied(a, cell)
	local rows, origin = EZD.Footprints[a.Type], a.Location
	local row = rows and rows[cell.Y - origin.Y + 1]
	local x = cell.X - origin.X + 1
	return row and x >= 1 and string.match(string.sub(row, x, x), "[xX+]")
end

local function buildingAt(player, cell)
	local at = Map.CenterOfCell(cell)
	local best, distance
	for _, a in ipairs(Map.ActorsInCircle(at, WDist.FromCells(3))) do
		if enemies(player, a.Owner) and accepts(a, "ez-ransom") then
			local p = a.CenterPosition
			local dx, dy = p.X - at.X, p.Y - at.Y
			local d = occupied(a, cell) and -1 or dx * dx + dy * dy
			if not best or d < distance or (d == distance and id(a) < id(best)) then
				best, distance = a, d
			end
		end
	end
	return best
end

local Attacks = {}

Attacks.gridattack = function(s, victim, target, info, shield)
	local duration = defended(victim, shield and info.DefendedDuration or info.Duration)
	for _, a in ipairs(victim.player.GetActors()) do
		affect(a, "ez-ddos", duration)
		if not shield then affect(a, "ez-blackout", defended(victim, info.BlackoutDuration)) end
	end
end

Attacks.ransomware = function(s, victim, target, info, shield)
	if affect(target, "ez-ransom", defended(victim, shield and info.DefendedDuration or info.Duration)) then
		tell(victim.player, "Ransomware locked one of your buildings. Move an Engineer next to it to clear the lock.")
	end
end

local function takeover(s, at, info)
	local units, keys = {}, {}
	for _, a in ipairs(Map.ActorsInCircle(at, WDist.FromCells(info.Radius or 6))) do
		if (EZD.Stealable[a.Type] or accepts(a, "ez-spoofed")) and enemies(s.player, a.Owner) then
			local key = id(a)
			units[key] = a
			keys[#keys + 1] = key
		end
	end
	if #keys == 0 then return false end
	table.sort(keys)
	addTrace(s, State[units[keys[1]].Owner.InternalName], info.Trace)

	local blocked = {}
	for _, key in ipairs(keys) do
		local unit = units[key]
		local victim = State[unit.Owner.InternalName]
		if blocked[victim.index] == nil then
			blocked[victim.index] = victim.lockdown > DateTime.GameTime or shielded(victim)
			tell(victim.player, "You are under cyber attack.")
		end
		if not blocked[victim.index] then
			if EZD.Stealable[unit.Type] then
				local e = Hijacked[key]
				if not e then
					e = { id = key, actor = unit, victim = victim.player.InternalName }
					Hijacked[key] = e
					Effects[#Effects + 1] = e
				end
				if not e.pending then Transfers[#Transfers + 1] = e end
				e.pending = s.player
				e.expires = DateTime.GameTime + defended(victim, info.Duration)
			else
				affect(unit, "ez-spoofed", defended(victim, info.SpoofDuration))
			end
		end
	end
	return true
end

local function attack(s, action, ghost)
	local info = EZD.Cyber[action]
	if s.bandwidth < info.Bandwidth or (info.Trace > 0 and s.lockout > DateTime.GameTime) then return end

	if action == "lockdown" then
		s.bandwidth = s.bandwidth - info.Bandwidth
		s.lockdown = DateTime.GameTime + info.Duration
		purge(s)
		tell(s.player, "Network lockdown: attacks purged.")
		return
	end

	if action == "takeover" then
		if takeover(s, Map.CenterOfCell(ghost.Location), info) then
			s.bandwidth = s.bandwidth - info.Bandwidth
			tell(s.player, "Drone takeover in progress.")
		else
			tell(s.player, "No enemy drones or guided units there. The signal was wasted.")
		end

		return
	end

	local target = buildingAt(s.player, ghost.Location)
	local victim = target and State[target.Owner.InternalName]
	if not victim then
		tell(s.player, "No enemy building there. The signal was wasted.")
		return
	end

	s.bandwidth = s.bandwidth - info.Bandwidth
	local shield = shielded(victim)

	-- The first attack each enemy aims at a shielded Cyber Centre hits a decoy.
	local decoy = target.Type == "ezcycmd" and id(target) .. ":" .. s.index
	if decoy and shield and not victim.decoyed[decoy] then
		victim.decoyed[decoy] = true
		traced(s, victim)
		return
	end

	addTrace(s, victim, info.Trace)
	if victim.lockdown > DateTime.GameTime then
		tell(s.player, "The attack was blocked by a network lockdown.")
		return
	end

	tell(victim.player, "You are under cyber attack" .. (shield and ": the Cyber Shield is holding." or "."))
	tell(s.player, "Cyber attack delivered.")
	Attacks[action](s, victim, target, info, shield)
end

local function hold(actor, condition, wanted)
	local key = id(actor) .. condition
	if wanted and not Held[key] then
		Held[key] = actor.GrantCondition(condition)
	elseif not wanted and Held[key] then
		actor.RevokeCondition(Held[key])
		Held[key] = nil
	end
end

-- Every 25 ticks: bandwidth, trace decay, and the holds on the Cyber Centre's powers.
local function network(s)
	local income = 0
	local powered = s.player.PowerState == "Normal"
	for kind, b in pairs(EZD.Bandwidth) do
		for _, a in ipairs(owned(s, kind)) do
			if not ransomed(a) and (powered or kind ~= "ezcycmd") then
				income = income + b.amount
			end
		end
	end

	s.bandwidth = math.min(MaxBandwidth, s.bandwidth + income)
	s.trace = math.max(0, s.trace - 1)

	local centres = owned(s, "ezcycmd")
	for _, cc in ipairs(centres) do
		hold(cc, "ez-traced", s.lockout > DateTime.GameTime)
		for _, action in ipairs(Actions) do
			local info = EZD.Cyber[action]
			hold(cc, "ez-lowbw-" .. action, s.bandwidth < info.Bandwidth)
		end
	end

	-- The shield is lost with the Cyber Centre.
	if #centres == 0 then
		for _, fw in ipairs(owned(s, ShieldedAt)) do fw.Destroy() end
	end
end

-- Spatial callbacks can overlap. Resolve each actor once, in creation order, before spending.
local function markers()
	table.sort(Pending, function(a, b) return id(a) < id(b) end)
	for _, a in ipairs(Pending) do
		local s = State[a.Owner.InternalName]
		attack(s, string.match(a.Type, "([^.]+)$"), a)
		a.Destroy()
	end
	-- Owner changes run at frame end. Coalesce simultaneous steals and honour a purge in this batch.
	for _, e in ipairs(Transfers) do
		if Hijacked[e.id] == e then
			e.actor.Stop()
			e.actor.Owner = e.pending
			e.thief, e.pending = e.pending.InternalName, nil
		end
	end
	Transfers, Pending = {}, {}
end

-- Drone carriers --------------------------------------------------------------

local function launch(target, attacker, damage)
	if damage ~= 0 or not attacker or attacker.IsDead or not attacker.IsInWorld then return end
	local drone = EZD.Carriers[attacker.Type]
	if not drone or target.IsDead then return end

	local from = attacker.CenterPosition
	local a = Actor.Create(drone, true, { Owner = attacker.Owner, CenterPosition = WPos.New(from.X, from.Y, from.Z + 1024) })
	Trigger.AfterDelay(1, function()
		if not a.IsDead and not target.IsDead then a.Attack(target, true, true) end
	end)
end

-- Lua hears every hit on an actor with this trigger, hundreds each tick late in a match, so nobody gets it before
-- the first carrier is on the map. Trees and mines refuse it: ask each kind once, as a refusal is slow.
local Unarmed, Refused = {}, {}
local function arm(a)
	local kind = a.Type
	if not Refused[kind] and not pcall(Trigger.OnDamaged, a, launch) then Refused[kind] = true end
end

local function armAll()
	for _, a in ipairs(Unarmed) do
		if not a.IsDead then arm(a) end
	end

	Unarmed = nil
end

local function watch(a)
	local key = id(a)
	if Watched[key] then return end
	Watched[key] = true
	local kind = a.Type
	-- A hydrogen bomb is on its way. The stock power pings only the launcher's side.
	if kind == "ezhbombmark" then
		for _, s in ipairs(Players) do
			if not s.player.IsAlliedWith(a.Owner) then Radar.Ping(s.player, a.CenterPosition, a.Owner.Color, 400) end
		end
	end

	if string.sub(kind, 1, 11) == "ezcy.ghost." then
		Pending[#Pending + 1] = a
	elseif a.HasProperty("Health") then
		-- A computer player has no click to get the soldiers out of the carrier a power sends it.
		if kind == "ezmobilise" and a.Owner.IsBot then
			Trigger.AfterDelay(100, function() if not a.IsDead then a.UnloadPassengers() end end)
		end

		if Unarmed and EZD.Carriers[kind] then armAll() end
		if Unarmed then Unarmed[#Unarmed + 1] = a else arm(a) end
	end
end

-- Status ----------------------------------------------------------------------

local function status(s)
	local text = EZD.Names[s.country]
	if s.has.ezcycmd then
		text = text .. " | Bandwidth " .. s.bandwidth .. ", trace " .. s.trace .. "%"
	end

	UserInterface.SetMissionText(text, s.player.Color)
end

-- The combined view of spectators and replays belongs to nobody: do not leave the last player's line there.
local function clearStatus()
	for _, s in ipairs(Players) do
		if s.player.IsLocalPlayer then return end
	end

	UserInterface.SetMissionText("")
end

-- For the unattended test (smoke.lua), which shares this script's Lua state.
ZeroDay = { State = State, setCountry = setCountry, ransomed = ransomed }

WorldLoaded = function()
	for _, p in ipairs(Player.GetPlayers(nil)) do
		if not p.IsNonCombatant then
			local s = { player = p, index = #Players + 1, bandwidth = 0, trace = 0,
				lockout = 0, lockdown = 0, decoyed = {}, has = {} }
			Players[#Players + 1] = s
			State[p.InternalName] = s
		end
	end

	for action in pairs(EZD.Cyber) do Actions[#Actions + 1] = action end
	table.sort(Actions)
	local tracked = { ezcycmd = true, [ShieldedAt] = true }
	for kind in pairs(EZD.Bandwidth) do tracked[kind] = true end
	for kind in pairs(tracked) do Tracked[#Tracked + 1] = kind end
	table.sort(Tracked)

	-- One circle over the whole map and the off-map approach used by support aircraft, updated before InstantHit
	-- impacts. An actor enters it once. Many small circles overlap and call Lua again at every crossing.
	local x, y = EZD.Width / 2, EZD.Height / 2
	Trigger.OnEnteredProximityTrigger(WPos.New(math.floor(x * 1024), math.floor(y * 1024), 0),
		WDist.FromCells(math.ceil(math.sqrt((x + 32) ^ 2 + (y + 32) ^ 2))), watch)

	assignCountries()
	for _, s in ipairs(Players) do census(s) end
end

Tick = function()
	local now = DateTime.GameTime
	if #Pending > 0 then markers() end
	if now % 25 == 3 then tickEffects() end

	for i, s in ipairs(Players) do
		if now % 25 == i % 25 then
			census(s)
			network(s)
			if s.player.IsLocalPlayer then status(s) end
		end
	end

	if now % 25 == 0 then clearStatus() end
end
