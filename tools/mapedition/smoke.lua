-- Probe for smoke.py: the start spots' countries, cash per kill, each cyber attack and its counters, drone
-- carriers, air defence and jammers against drones, every unit renders, a computer player with every
-- support power, and computer players building. It runs after ezd.lua and wraps its callbacks.
local countries = EZD.Countries
local me, enemy, victim
local gameLoaded, gameTick = WorldLoaded, Tick

local function report(ok, what)
	print((ok and "ok   " or "FAIL ") .. what)
end

local function make(kind, owner, x, y)
	return Actor.Create(kind, true, { Owner = owner, Location = CPos.New(x, y) })
end

local function state(player)
	return ZeroDay.State[player.InternalName]
end

local function count(player, kind)
	return #player.GetActorsByType(kind)
end

local function after(ticks, f)
	Trigger.AfterDelay(ticks, f)
end

local function only(player, country)
	local others = 0
	for _, c in ipairs(countries) do
		if c ~= country and player.HasPrerequisites({ "bonus." .. c }) then others = others + 1 end
	end

	return player.HasPrerequisites({ "bonus." .. country }) and others == 0
end

local function startCountries()
	local home = EZD.Homes[StartX .. "," .. StartY]
	report(home ~= nil and state(me).country == home and only(me, home), "start spot gives " .. tostring(home))
	local seen = {}
	for _, name in ipairs({ "Multi0", "Bot1", "Bot2", "Dummy" }) do
		local p = Player.GetPlayer(name)
		local c = state(p).country
		report(c ~= nil and not seen[c] and only(p, c), name .. " has its own country: " .. tostring(c))
		if c then seen[c] = true end
	end
end

local function everyCountry(done)
	local s = state(me)
	local mine = make("ezmbt", me, StartX + 6, StartY + 3)
	local second = make("ezmbt", me, StartX + 7, StartY + 3)
	s.tanks = { mine, second }
	-- Two countries that start with different tanks.
	local new = EZD.Tanks.germany and "germany" or nil
	for _, c in ipairs(countries) do
		if EZD.Tanks[c] then new = new or c end
	end

	local old
	for _, c in ipairs(countries) do
		if EZD.Tanks[c] ~= EZD.Tanks[new] then old = old or c end
	end

	local function step(i)
		if i > #countries then
			return done()
		end

		local c = countries[i]
		ZeroDay.setCountry(s, c)
		after(5, function()
			me = Player.GetPlayer("Multi0")
			local tank = EZD.Tanks[c] or "ezmbt"
			report(only(me, c) and count(me, tank) >= 1, c .. ": bonus and starting tank " .. tank)
			step(i + 1)
		end)
	end

	after(1, function()
		ZeroDay.setCountry(s, old)
		after(1, function()
			mine, second = s.tanks[1], s.tanks[2]
			mine.Move(CPos.New(StartX + 25, StartY))
			second.Move(CPos.New(StartX + 26, StartY))
		end)
		after(6, function()
			ZeroDay.setCountry(s, new)
			mine.Stop()
			second.Stop()
			after(5, function()
				report(mine.IsDead and second.IsDead and count(me, EZD.Tanks[new]) == 2, "Stop cannot save replaced moving tanks (" ..
					old .. " to " .. new .. ")")
				step(1)
			end)
		end)
	end)
end

-- Dummy, which has no income, shoots what Multi0 owns. Cash per kill is a lobby option: nothing while it is off, a
-- tenth of the price for each once it is on, and never anything for free drones.
local function feud(done)
	local x, y = VictimX, VictimY
	report(not me.HasPrerequisites({ "global-bounty" }) and me.HasPrerequisites({ "global-reusable-engineers" }),
		"cash per kill is off by default, reusable engineers are on (bounty=" .. tostring(me.HasPrerequisites({ "global-bounty" })) .. ", engineers=" .. tostring(me.HasPrerequisites({ "global-reusable-engineers" })) .. ")")

	local function volley(kinds, paid, next_)
		local cash, value, left = victim.Cash, 0, {}
		for i, kind in ipairs(kinds) do
			local target = make(kind, me, x + i * 3, y + 8)
			if target.HasProperty("Stance") then target.Stance = "HoldFire" end
			local shooters = { make("e3", victim, x + i * 3, y + 12), make("e3", victim, x + i * 3 + 1, y + 12) }
			value, left[kind] = value + (Costs[kind] or 0), true
			Trigger.OnKilled(target, function(_, attacker)
				if attacker.Owner == victim then left[kind] = nil end
			end)
			after(5, function()
				target.Health = 1
				for _, a in ipairs(shooters) do a.Attack(target, true, true) end
			end)
			after(290, function()
				for _, a in ipairs(shooters) do if not a.IsDead then a.Destroy() end end
			end)
		end

		-- Just before the drones' batteries run out.
		after(290, function()
			local got = victim.Cash - cash
			report(next(left) == nil and value > 0 and got == (paid and value / 10 or 0),
				#kinds .. " kills worth " .. value .. " pay " .. got .. " with cash per kill " .. (paid and "on" or "off") ..
				(next(left) and "; not shot down: " .. next(left) or ""))
			next_()
		end)
	end

	volley({ "ezmbt", "tent" }, false, function()
		-- What the lobby option does (smoke.py).
		for _, p in ipairs({ me, victim }) do p.GrantCondition("smoke-bounty") end
		after(25, function()
			volley({ "ezmbt", "ezswarm", "tent", "ezmicro", "ezloiterround" }, true, done)
		end)
	end)
end

-- One engineer of Multi0 captures two buildings of Dummy.
local function engineers(x, y)
	local engineer = make("e6", me, x, y)
	local first, second = make("tent", victim, x + 2, y - 1), make("tent", victim, x + 2, y + 3)
	-- Buildings can be captured once their build-up has ended.
	after(100, function() engineer.Capture(first) end)
	after(700, function()
		report(not first.IsDead and first.Owner == me and not engineer.IsDead and engineer.IsInWorld,
			"an engineer survives a capture (captured=" .. tostring(not first.IsDead and first.Owner == me) .. ", alive=" .. tostring(not engineer.IsDead) .. ")")
		if engineer.IsDead then return end
		engineer.Capture(second)
		after(700, function()
			report(not second.IsDead and second.Owner == me and not engineer.IsDead, "and captures again")
			for _, a in ipairs({ first, second, engineer }) do if not a.IsDead then a.Destroy() end end
		end)
	end)
end

local function ghost(owner, action, x, y)
	make("ezcy.ghost." .. action, owner, x, y)
end

-- Multi0 attacks Dummy; Dummy's power output and dome tell what arrived.
local function cyber(done)
	local shield, unpowered
	local x, y = VictimX, VictimY
	make("camera", victim, x, y)
	local plant = make("apwr", victim, x, y)
	make("apwr", victim, x + 4, y)
	make("dome", victim, x + 8, y)
	local mine = make("apwr", me, StartX - 6, StartY + 10)
	local drone
	local s, v = state(me), state(victim)
	local full, mineFull
	s.bandwidth, v.bandwidth = 200, 200

	local yard = make("fact", victim, x - 8, y + 6)
	local gun = make("gun", victim, x - 9, y + 6)
	after(10, function()
		s.bandwidth = 100
		ghost(me, "ransomware", x - 8, y + 6)
		ghost(me, "ransomware", x - 9, y + 6)
		after(5, function()
			report(ZeroDay.ransomed(yard) and not ZeroDay.ransomed(gun), "occupied yard cell beats nearer gun")
			report(s.bandwidth >= 30 and s.bandwidth < 70, "second marker cannot overspend bandwidth")
			s.bandwidth, s.trace = 200, 0
			yard.Destroy()
			gun.Destroy()
		end)
	end)

	-- Long enough for the dome's build-up animation.
	after(150, function()
		full = victim.PowerProvided
		mineFull = me.PowerProvided
		local domes = {}
		for _, d in ipairs(victim.GetActorsByType("dome")) do domes[#domes + 1] = d.Location.X .. "," .. d.Location.Y .. " hp " .. d.Health end
		report(victim.HasPrerequisites({ "ez.uplink" }), "victim has an uplink (domes " .. table.concat(domes, "; ") ..
			", prereq " .. tostring(victim.HasPrerequisites({ "dome" })) .. ", power " .. victim.PowerState .. ")")
		ghost(me, "gridattack", x + 8, y)
		after(20, function()
			report(victim.PowerProvided < full and not victim.HasPrerequisites({ "ez.uplink" }),
				"grid attack blacks out power (" .. victim.PowerProvided .. "/" .. full .. ") and the dome")
			report(s.trace > 0, "grid attack raises the trace to " .. s.trace)
			after(800, function()
				report(victim.PowerProvided == full and victim.HasPrerequisites({ "ez.uplink" }), "grid attack wears off")

				-- Ransomware on one plant, then an engineer.
				s.trace = 0
				ghost(me, "ransomware", x, y)
				after(20, function()
					local locked = victim.PowerProvided
					report(locked < full, "ransomware locks a power plant (" .. locked .. "/" .. full .. ")")
					local engineer = make("e6", victim, x - 1, y)
					after(40, function()
						report(victim.PowerProvided == full, "an engineer unlocks it")
						engineer.Destroy()

						-- Takeover of drones.
						drone = make("ezstrike", victim, x + 2, y + 6)
						drone.Stance = "HoldFire"
						s.trace, s.bandwidth = 0, 200
						ghost(me, "takeover", x + 2, y + 6)
						after(20, function()
							report(not drone.IsDead and drone.Owner.InternalName == "Multi0", "drone takeover steals a drone")
							local third = state(enemy)
							third.bandwidth, third.trace, third.lockout = 200, 0, 0
							ghost(enemy, "takeover", drone.Location.X, drone.Location.Y)
							after(10, function()
								report(drone.Owner.InternalName == "Bot1", "another player can take the stolen drone")
							end)
							after(800, function()
								report(not drone.IsDead and drone.Owner.InternalName == "Dummy", "the stolen drone returns")
								drone.Destroy()

								-- Lockdown purges the attack on our plant. Only Sweden has it.
								if not EZD.Cyber.lockdown then return shield() end
								s.bandwidth, v.bandwidth = 200, 200
								ghost(victim, "ransomware", StartX - 6, StartY + 10)
								after(20, function()
									report(me.PowerProvided < mineFull, "the enemy ransoms our plant")
									ghost(me, "lockdown", StartX, StartY)
									after(20, function()
										report(me.PowerProvided == mineFull, "network lockdown purges it")
										ghost(victim, "ransomware", StartX - 6, StartY + 10)
										after(20, function()
											report(me.PowerProvided == mineFull, "and blocks the next attack")
											shield()
										end)
									end)
								end)
							end)
						end)
					end)
				end)
			end)
		end)
	end)

	shield = function()
		local centre = make("ezcycmd", victim, x + 4, y + 4)
		make("ezcyfw", victim, x, y)
		s.trace, s.lockout, s.bandwidth = 0, 0, 200
		after(20, function()
			local before = victim.PowerProvided
			ghost(me, "gridattack", x + 8, y)
			after(20, function()
				report(victim.PowerProvided == before, "cyber shield prevents the blackout")
				local cameras = count(victim, "camera")
				s.bandwidth, s.trace = 200, 0
				ghost(me, "gridattack", x + 4, y + 4)
				ghost(me, "ransomware", x, y)
				after(20, function()
					report(s.lockout > DateTime.GameTime and s.trace == 0, "the shielded centre is a decoy: attacker traced")
					report(count(me, "ezcycmd") == 0 or count(victim, "camera") > cameras, "the attacker is revealed")
					report(not ZeroDay.ransomed(plant) and s.bandwidth >= 120, "decoy lockout stops the next marker")
					unpowered(centre)
				end)
			end)
		end)
	end

	unpowered = function(centre)
		for _, a in ipairs(victim.GetActorsByType("apwr")) do a.Destroy() end
		after(30, function()
			s.trace, s.lockout, s.bandwidth = 0, 0, 200
			v.decoyed = {}
			ghost(me, "ransomware", x + 4, y + 4)
			after(10, function()
				report(victim.PowerState ~= "Normal" and ZeroDay.ransomed(centre) and not next(v.decoyed),
					"an unpowered centre cannot use its decoy")
				v.lockout, v.bandwidth = DateTime.GameTime + 300, 0
				after(30, function()
					report(not centre.AcceptsCondition("ez-traced") and not centre.AcceptsCondition("ez-lowbw-gridattack"),
						"centre starts captured test with both holds")
					s.lockout, s.bandwidth = 0, 200
					centre.Owner = me
					after(40, function()
						report(centre.AcceptsCondition("ez-traced") and centre.AcceptsCondition("ez-lowbw-gridattack"),
							"captured centre sheds the former owner's holds")
						report(count(victim, "ezcyfw") == 0, "the shield is lost with the Cyber Centre")
						centre.Destroy()
						done()
					end)
				end)
			end)
		end)
	end
end

local function carriers(x, y)
	local seen = {}
	local kinds = {}
	for _, kind in ipairs({ "ezswarm", "ezfpvtruck", "ezlancet", "ezwingswarm" }) do
		if EZD.Carriers[kind] then kinds[#kinds + 1] = kind end
	end

	for i, kind in ipairs(kinds) do
		local target = make("fix", victim, x + 6, y + i * 7)
		local shooter = make(kind, me, x, y + i * 7)
		local full = target.Health
		local drone = EZD.Carriers[kind]
		if kind == "ezswarm" then
			shooter.GiveLevels(1, true)
			local shots, clean = 0, true
			Trigger.OnDamaged(target, function(_, attacker, damage)
				if attacker == shooter then
					shots = shots + 1
					clean = clean and damage == 0
				end
			end)
			after(180, function()
				report(shots >= 3 and clean, "veteran swarm fires a harmless full burst on a new building")
			end)
		end
		after(1, function() shooter.Attack(target, true, true) end)
		local function watch(n)
			if count(me, drone) > 0 then seen[kind] = true end
			if n > 0 then after(10, function() watch(n - 1) end) end
		end

		watch(60)
		after(700, function()
			local left = target.IsDead and 0 or target.Health
			report(seen[kind] and left < full, kind .. " launches " .. drone .. " drones that damage (" .. left .. "/" .. full .. ")")
			if not shooter.IsDead then shooter.Destroy() end
		end)
	end
end

local function counters(x, y)
	-- Power first: an actor made by Lua while its owner is short of power stays switched off until the
	-- power state next changes, even if a plant made with it has ended the shortage.
	for i = 0, 3 do make("apwr", victim, x + 8 + i * 4, y + 3) end
	after(30, function()
		-- Air defence shoots a drone down on the way in.
		local guns = {}
		for i = 0, 2 do guns[i + 1] = make("agun", victim, x + 8 + i, y) end
		local target = make("silo", victim, x + 12, y)
		local drone = make("ezloiter", me, x - 14, y)
		make("camera", me, x + 12, y)
		make("camera", victim, x + 6, y)
		after(20, function() drone.Attack(target, true, true) end)
		after(500, function()
			report(drone.IsDead and not target.IsDead, "air defence shoots a drone down (drone dead " .. tostring(drone.IsDead) .. ", silo dead " .. tostring(target.IsDead) .. ")")
			-- They would shoot at the helicopters that cross later.
			for _, gun in ipairs(guns) do if not gun.IsDead then gun.Destroy() end end
		end)
	end)

	-- A jammer wears down a drone that stays near it.
	local jammer = make("mrj", victim, x, y + 14)
	local jammed = make("ezscout", me, x + 2, y + 14)
	local full = jammed.Health
	after(100, function()
		report(jammed.IsDead or jammed.Health < full, "a jammer wears a drone down")
		-- It jams radar too, over 18 cells: on Europe that reaches Bot1's dome, which its strikes need.
		jammer.Destroy()
	end)
end

local function duel(kind, x, y, done)
	local target = make("dd", enemy, x + 4, y)
	-- A destroyer that shoots back often sinks the sea drone first; this checks that the attack lands.
	target.Stance = "HoldFire"
	local shooter = make(kind, me, x, y)
	local full = target.Health
	after(10, function() shooter.Attack(target, true, true) end)
	after(400, function()
		local left = target.IsDead and 0 or target.Health
		report(left < full, kind .. " fights a destroyer (" .. left .. "/" .. full .. ")")
		if not target.IsDead then target.Destroy() end
		if not shooter.IsDead then shooter.Destroy() end
		done()
	end)
end

-- Every ship, ordered from a real yard: it has to come out of it, and sail when told to.
local launched = false
local function shipyard(done)
	local yard = make("syrd", me, WaterX + 6, WaterY + 2)
	local kinds, born = { "ss", "ezs80", "dd", "ca", "ezsea", "lst" }, {}
	local function step(i)
		local kind = kinds[i]
		if not kind then
			yard.Destroy()
			return after(20, done)
		end

		yard.Produce(kind)
		after(60, function()
			local ship = me.GetActorsByType(kind)[1]
			report(ship ~= nil, "the naval yard launches " .. kind)
			if not ship then
				yard.Destroy()
				return after(20, done)
			end

			local from = ship.Location
			ship.Stop()
			ship.Move(CPos.New(WaterX + 1, WaterY + 6))
			after(150, function()
				report(not ship.IsDead and ship.Location ~= from, kind .. " sails")
				if not ship.IsDead then ship.Destroy() end
				after(10, function() step(i + 1) end)
			end)
		end)
	end

	step(1)
end

-- Something left to shoot at, well away from Bot1, and visible to it.
local function targets()
	local at = EnemyStarts[1]
	for i = 0, 3 do
		make("apwr", Player.GetPlayer("Bot2"), at[1] - 6 + i * 4, at[2] + 6)
	end

	make("camera", enemy, at[1], at[2] + 6)
	make("ezstrike", Player.GetPlayer("Bot2"), at[1], at[2] + 8)
end

-- A stolen drone whose owner is out by the time it would go back.
local function orphan(done)
	local s = state(me)
	local at = EnemyStarts[2]
	local drone = make("ezstrike", victim, at[1], at[2] + 10)
	drone.Stance = "HoldFire"
	s.bandwidth, s.trace, s.lockout = 200, 0, 0
	state(victim).lockdown = 0

	ghost(me, "takeover", at[1], at[2] + 10)
	after(10, function()
		report(not drone.IsDead and drone.Owner.InternalName == "Multi0", "a drone is stolen from a player about to lose")
		after(200, function()
			for _, a in ipairs(victim.GetActors()) do
				if a.HasProperty("Health") then a.Destroy() end
			end

			after(650, function()
				report(me.IsAlliedWith(victim), "the victim is out")
				report(drone.IsDead, "its stolen drone does not come back")
				done()
			end)
		end)
	end)
end

-- Bot1 gets every country and, in three steps, the buildings behind each power.
local function arsenal()
	local x, y = BotX, BotY
	for _, country in ipairs(countries) do enemy.GrantCondition("ez-country-" .. country) end

	for i = 0, 11 do make("apwr", enemy, x - 14 + i % 6 * 4, y - 12 - math.floor(i / 6) * 4) end
	after(30, function()
		make("fact", enemy, x + 8, y - 6)
		make("weap", enemy, x + 8, y + 3)
		make("dome", enemy, x - 10, y - 3)
		make("ezcycmd", enemy, x - 10, y + 6)
		make("syrd", enemy, WaterX + 1, WaterY + 4)
		-- The bot only targets what it can see.
		for _, at in ipairs(EnemyStarts) do make("camera", enemy, at[1], at[2]) end
		make("camera", enemy, StartX, StartY)
		targets()
		after(900, function()
			targets()
			print("tick " .. DateTime.GameTime .. ": Bot1 tech centre")
			make("atek", enemy, x - 10, y + 2)
			after(5, function()
				report(enemy.HasPrerequisites({ "ez.strike.missile", "ez.strike.gunrun", "ez.strike.drop" }),
					"a tech centre brings the strikes")
			end)
		end)
		after(1800, function()
			targets()
			print("tick " .. DateTime.GameTime .. ": Bot1 Strategic Command")
			make("ezhvcms", enemy, x - 6, y - 3)
		end)
		after(2500, function()
			report(enemy.HasPrerequisites({ "ez.uplink" }), "Bot1's radar works")
		end)
	end)
end

-- Bot2 builds undisturbed: its buildings take no damage (smoke.py), because Bot1's strikes aim at its base.
local botEver, botDome = {}, nil
local function botWatch()
	local bot = Player.GetPlayer("Bot2")
	-- Nor do cyber attacks lock its production: Bot1's come every 200 ticks.
	state(bot).lockdown = DateTime.GameTime + 1000
	for _, a in ipairs(bot.GetActors()) do
		if string.sub(a.Type, 1, 2) == "ez" then botEver[a.Type] = true end
	end

	botDome = botDome or count(bot, "dome") > 0 and DateTime.GameTime or nil
	Trigger.AfterDelay(100, botWatch)
end

-- Its rules allow a dome from tick 3000, after the opening; how long that takes depends on its economy.
local function botReport(done)
	if not botDome and DateTime.GameTime < 9000 then
		after(100, function() botReport(done) end)
		return
	end

	local kinds = {}
	for kind in pairs(botEver) do kinds[#kinds + 1] = kind end
	table.sort(kinds)
	local bot = Player.GetPlayer("Bot2")
	if not botDome then
		local has = {}
		for _, a in ipairs(bot.GetActors()) do has[a.Type] = (has[a.Type] or 0) + 1 end
		local list = {}
		for kind, n in pairs(has) do list[#list + 1] = kind .. ":" .. n end
		table.sort(list)
		print("Bot2 has $" .. bot.Cash + bot.Resources .. ", power " .. bot.PowerProvided .. "/" .. bot.PowerDrained .. ": " .. table.concat(list, " "))
	end

	report(#kinds > 0 and botDome, "Bot2 (" .. state(bot).country .. ") built " .. table.concat(kinds, " ") .. ", dome by tick " .. tostring(botDome))
	done()
end

-- From Multi0's land over the sea to another start's: a landing craft, a squad by helicopter and a tank on its hook.
local crossings = 0
local function cross()
	if not Crossing then return end
	local from, to, land = CPos.New(Crossing[1], Crossing[2]), CPos.New(Crossing[3], Crossing[4]), CPos.New(Crossing[5], Crossing[6])
	local function landed(a)
		if a.IsDead or not a.IsInWorld then return false end
		local dx, dy = a.Location.X - land.X, a.Location.Y - land.Y
		return dx * dx + dy * dy <= 144
	end

	local function await(what, units, limit)
		crossings = crossings + 1
		local function look(left)
			local there = 0
			for _, a in ipairs(units) do if landed(a) then there = there + 1 end end
			if there < #units and left > 0 then return after(25, function() look(left - 25) end) end
			report(there == #units, what .. " crosses the sea: " .. there .. "/" .. #units .. " ashore")
			for _, a in ipairs(units) do if not a.IsDead and a.IsInWorld then a.Destroy() end end
			crossings = crossings - 1
		end

		look(limit)
	end

	local function load(transport, kinds)
		local units = {}
		for i, kind in ipairs(kinds) do
			units[i] = Actor.Create(kind, false, { Owner = me })
			transport.LoadPassenger(units[i])
		end

		return units
	end

	local craft = make("lst", me, from.X, from.Y)
	local cargo = load(craft, { "ezmbt", "e1", "e6" })
	craft.Move(to)
	craft.UnloadPassengers(land)
	await("a landing craft's load", cargo, SeaTicks)

	if not Flies then return end
	local lift = make("ezchinook", me, StartX - 3, StartY + 2)
	local squad = load(lift, { "e1", "e1", "e3" })
	lift.UnloadPassengers(land)
	await("a Chinook's squad", squad, AirTicks)

	local crane, tank = make("ezchinook", me, StartX - 3, StartY - 2), make("ezmbt", me, StartX - 2, StartY + 4)
	after(5, function()
		crane.PickupCarryable(tank)
		crane.DeliverCarryable(land)
	end)
	await("a tank on a Chinook's hook", { tank }, AirTicks)
end

local function parade(x, y)
	local placed, skipped = 0, {}
	-- Power-strike aircraft crash without the target their support power gives them.
	for i, kind in ipairs(Units) do
		local ok = not Strikes[kind] and pcall(make, kind, me, x + (i - 1) % 12 * 2, y + math.floor((i - 1) / 12) * 2)
		if ok then placed = placed + 1 else table.insert(skipped, kind) end
	end

	print("parade: " .. placed .. " placed, not placeable: " .. table.concat(skipped, " "))
end

-- The hydrogen bomb, after everything else. First the blast itself, on friend and foe at known distances; then
-- Bot1 gets the silo, without power and under ransomware, and fires once it has both back.
local function hydrogen(done)
	local side = StartX < EZD.Width / 2 and 1 or -1
	local x, y = StartX, StartY + 24 < EZD.Height - 8 and StartY + 24 or StartY - 24
	local function at(kind, owner, distance, row)
		local a = make(kind, owner, x + side * distance, y + (row or 0))
		if a.HasProperty("Stance") then a.Stance = "HoldFire" end
		return a
	end

	local doomed = { at("powr", me, 0), at("ezmbt", victim, 3, 1), at("e1", me, 4, -2), at("powr", victim, 4, 2),
		at("ezmbt", me, 6, -1) }
	local hurt, safe = at("fact", victim, 9), at("ezmbt", victim, 19)
	-- Radar.Ping leaves no trace a script can read: count the calls ezd.lua makes.
	local radar, pinged = Radar, {}
	Radar = { Ping = function(player, ...) pinged[player.InternalName] = true return radar.Ping(player, ...) end }
	local marker = make("ezhbombmark", me, x, y)
	local hurtBefore, safeBefore
	after(395, function()
		report(not marker.IsDead and marker.IsInWorld, "the bomb gives twelve seconds' warning")
		Radar = radar
		report(pinged.Bot1 and pinged.Bot2 and pinged.Dummy and not pinged.Multi0, "the launcher's enemies get a radar ping")
		hurtBefore, safeBefore = hurt.Health, safe.Health
	end)
	after(440, function()
		local gone = 0
		for _, a in ipairs(doomed) do if a.IsDead then gone = gone + 1 end end
		local left = {}
		for _, a in ipairs(Map.ActorsInCircle(Map.CenterOfCell(CPos.New(x, y)), WDist.New(6 * 1024), function(a)
			return a.HasProperty("Health") and a.Type ~= "ezhbombmark"
		end)) do left[#left + 1] = a.Type end

		report(marker.IsDead and gone == #doomed, "the bomb destroys friend and foe within 7 cells: " .. gone .. "/" .. #doomed)
		report(#left == 0, "nothing is left in the middle: " .. table.concat(left, " "))
		report(not hurt.IsDead and hurt.Health < hurtBefore, "a construction yard at 9 cells is damaged: " ..
			(hurt.IsDead and "destroyed" or hurt.Health .. "/" .. hurt.MaxHealth))
		report(not safe.IsDead and safe.Health == safeBefore, "a tank at 19 cells is untouched")

		report(enemy.HasPrerequisites({ "atek", "ezhvcms", "ez.hbomb" }), "the silo's prerequisites are met, the lobby option is on")
		local function starve()
			for _, kind in ipairs({ "powr", "apwr", "eznuclear", "ezfusion" }) do
				for _, a in ipairs(enemy.GetActorsByType(kind)) do a.Destroy() end
			end
		end

		local silo = make("ezhbomb", enemy, BotX + 8, BotY + 10)
		local engineer = make("e6", victim, BotX + 7, BotY + 13)
		local centre = make("atek", enemy, BotX + 12, BotY + 10)
		local starving = true
		local function watchPower()
			if not starving then return end
			starve()
			after(10, watchPower)
		end

		watchPower()
		after(700, function()
			-- Long enough for both to be finished: nothing under construction can be captured.
			report(engineer.CanCapture(centre) and not engineer.CanCapture(silo), "an engineer cannot capture the silo")
			engineer.Destroy()
			centre.Destroy()
			report(enemy.PowerState ~= "Normal" and count(enemy, "ezhbombmark") == 0, "without power the silo does not charge")
			starving = false
			local token = silo.GrantCondition("ez-ransom")
			for i = 0, 11 do make("apwr", enemy, BotX - 14 + i % 6 * 4, BotY - 12 - math.floor(i / 6) * 4) end
			after(700, function()
				report(enemy.PowerState == "Normal" and count(enemy, "ezhbombmark") == 0, "ransomware stops the charge")
				silo.RevokeCondition(token)
				local function wait(left)
					local marks = enemy.GetActorsByType("ezhbombmark")
					if #marks == 0 and left > 0 then return after(25, function() wait(left - 25) end) end
					report(#marks == 1, "Bot1 charges and fires the hydrogen bomb")
					if #marks == 1 then
						print("tick " .. DateTime.GameTime .. ": Bot1's bomb aims at " .. tostring(marks[1].Location))
					end

					silo.Destroy()
					after(450, function()
						report(count(enemy, "ezhbombmark") == 0, "Bot1's bomb went off")
						done()
					end)
				end

				wait(1500)
			end)
		end)
	end)
end

WorldLoaded = function()
	gameLoaded()
	Trigger.AfterDelay(200, botWatch)
	me = Player.GetPlayer("Multi0")
	enemy = Player.GetPlayer("Bot1")
	victim = Player.GetPlayer("Dummy")
	local start = CPos.New(StartX, StartY)
	local x, y = start.X, start.Y
	Camera.Position = Map.CenterOfCell(start)
	startCountries()
	after(25, function()
		me.Cash = 200000
		make("fact", me, x - 8, y - 6)
		for i = 0, 5 do make("apwr", me, x - 14 + i * 4, y + 6) end
		make("dome", me, x + 3, y - 7)
		make("atek", me, x + 7, y - 7)
		make("tent", me, x - 12, y - 1)
		make("ezhub", me, x - 12, y + 2)
		after(30, function()
			after(60, function()
				everyCountry(function()
					report(true, "all countries")
					feud(function()
						engineers(VictimX + 12, VictimY + 16)
						parade(x - 10, y + 14)
						carriers(x + 22, y - 14)
						counters(x + 20, y + 24)
						after(800, function()
							cross()
							cyber(function()
								arsenal()
								after(2700, function()
									orphan(function()
										botReport(function()
											local function finish()
												if crossings > 0 or not launched then return after(25, finish) end
												hydrogen(function() print("PROBE DONE") end)
											end

											finish()
										end)
									end)
								end)
							end)
						end)
					end)
				end)
			end)

			duel("dd", WaterX, WaterY + 1, function()
				-- Destroyed ships leave their cells a few ticks later, and the bot may have moved them: use another lane.
				after(20, function()
					duel("ezsea", WaterX, WaterY + 6, function()
						after(20, function()
							duel("ss", WaterX, WaterY + 1, function()
								after(20, function() shipyard(function() launched = true end) end)
							end)
						end)
					end)
				end)
			end)
		end)
	end)
end

Tick = function()
	gameTick()
end
