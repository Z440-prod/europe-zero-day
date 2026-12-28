-- Probe for units.py, which writes the tables it reads (Items, CountryList, PowerOrders, North, South, Only).
-- It runs after ezd.lua and wraps its callbacks.
local me, dummy, placer
local gameLoaded, gameTick = WorldLoaded, Tick

local function report(ok, what)
	print((ok and "ok   " or "FAIL ") .. what)
end

local function after(ticks, f)
	Trigger.AfterDelay(ticks, f)
end

local function make(kind, owner, x, y)
	return Actor.Create(kind, true, { Owner = owner, Location = CPos.New(x, y) })
end

local function alive(a)
	return a ~= nil and not a.IsDead and a.IsInWorld
end

local function remove(a)
	if alive(a) then a.Destroy() end
end

local function await(cond, timeout, done)
	local function look(left)
		if cond() then return done(true) end
		if left <= 0 then return done(false) end
		after(5, function() look(left - 5) end)
	end

	look(timeout)
end

-- Run jobs (functions of a continuation) one after another.
local function chain(jobs, done)
	local function step(i)
		if not jobs[i] then return done() end
		jobs[i](function() after(1, function() step(i + 1) end) end)
	end

	step(1)
end

local function parallel(lanes, done)
	local left = #lanes
	if left == 0 then return done() end
	for _, jobs in ipairs(lanes) do
		chain(jobs, function()
			left = left - 1
			if left == 0 then done() end
		end)
	end
end

-- Stock Red Alert's Utils has no Map.
local function map(list, f)
	local out = {}
	for i, v in ipairs(list) do out[i] = f(v) end
	return out
end

local function sorted(filter)
	local out = {}
	for name, item in pairs(Items) do
		if not filter or filter(item, name) then out[#out + 1] = name end
	end

	table.sort(out)
	return out
end

local function has(list, value)
	for _, v in ipairs(list) do if v == value then return true end end
	return false
end

-- The base -------------------------------------------------------------------

local born = {}
local factories = {
	Vehicle = { "weap", 170, 222 },
	Infantry = { "tent", 170, 236 },
	Aircraft = { "afld", 170, 250 },
	Ship = { "syrd", 170, North - 6 },
	Drone = { "ezhub", 150, 250 },
}

local yard = {}
local function factory(key)
	local f = factories[key]
	if not alive(yard[key]) then yard[key] = make(f[1], me, f[2], f[3]) end
	return yard[key]
end

local function base()
	for i = 0, 29 do make("powr", me, 40 + 3 * (i % 10), 200 + 4 * math.floor(i / 10)) end
	make("fact", me, 120, 222)
	make("proc", me, 140, 236)
	make("ezhvcms", me, 160, 236)
	make("dome", me, 140, 222)
	make("fix", me, 150, 222)
	make("ezcycmd", me, 150, 236)
	for key in pairs(factories) do factory(key) end
end

local tek
local function country(c, done)
	remove(tek)
	after(5, function()
		ZeroDay.setCountry(ZeroDay.State[me.InternalName], c)
		tek = make("eztek" .. c, me, 140, 250)
		after(30, done)
	end)
end

-- Production -----------------------------------------------------------------

local function inside(a, building, size)
	local dx, dy = a.Location.X - building.Location.X, a.Location.Y - building.Location.Y
	return dx >= 0 and dy >= 0 and dx < size[1] and dy < size[2]
end

-- Order one unit from the queue a player uses, and hand it to done, or nothing if it never appeared.
local function order(c, kind, done)
	local item = Items[kind]
	for _, k in ipairs({ "Vehicle", "Infantry", "Aircraft", "Ship", "Drone" }) do factory(k) end
	born[kind] = nil
	me.Cash = 1000000
	local accepted = me.Build({ kind }) and me.IsProducing(kind)
	if not accepted then
		report(false, c .. ": the queue refuses " .. kind)
		return done()
	end

	await(function() return born[kind] ~= nil end, 1500, function(ok)
		if ok then return done(born[kind][1], born[kind][2]) end
		report(false, c .. ": " .. kind .. " is built but never leaves the queue")
		-- A queue without a factory empties itself.
		for _, f in pairs(yard) do remove(f) end
		after(50, function()
			for _, k in ipairs({ "Vehicle", "Infantry", "Aircraft", "Ship", "Drone" }) do factory(k) end
			after(20, done)
		end)
	end)
end

local function produce(c, kind)
	return function(done)
		local item = Items[kind]
		order(c, kind, function(unit, producer)
			if not unit then return done() end
			local size = Items[producer.Type] and Items[producer.Type].size or { 3, 3 }
			local target = item.water and CPos.New(producer.Location.X + 12, North - 14) or
				CPos.New(producer.Location.X + 12, producer.Location.Y + 5)
			after(40, function()
				if unit.IsDead then
					report(false, c .. ": " .. kind .. " dies leaving " .. producer.Type)
					return done()
				end

				if unit.HasProperty("Stop") then unit.Stop() end
				unit.Move(target)
				local from = unit.Location
				await(function()
					if unit.IsDead then return true end
					local dx, dy = unit.Location.X - target.X, unit.Location.Y - target.Y
					return dx * dx + dy * dy <= 16
				end, 900, function(arrived)
					if unit.IsDead then
						report(false, c .. ": " .. kind .. " died on its way")
					else
						report(arrived and not inside(unit, producer, size), c .. ": " .. kind .. " leaves " .. producer.Type ..
							" and moves" .. (arrived and "" or " (at " .. unit.Location.X .. "," .. unit.Location.Y .. " from " .. from.X .. "," .. from.Y .. ")"))
					end

					remove(unit)
					done()
				end)
			end)
		end)
	end
end

local function production(done)
	chain(map(CountryList, function(c)
		return function(next_)
			country(c, function()
				-- What the queues offer, against what the country can ever hold.
				for _, name in ipairs(sorted()) do
					local item = Items[name]
					if item.kind == "building" or item.kind == "upgrade" then
						local should = has(item.countries, c)
						local can = me.HasPrerequisites(item.prerequisites)
						if name ~= "ezcyfw" and should ~= can then
							report(false, c .. ": " .. name .. (should and " is not offered" or " is offered but should not be"))
						end
					end
				end

				local lanes, byQueue = {}, {}
				for _, name in ipairs(sorted(function(item) return item.kind == "unit" or item.kind == "aircraft" end)) do
					local item = Items[name]
					if has(item.countries, c) then
						if not byQueue[item.queue] then
							byQueue[item.queue] = {}
							lanes[#lanes + 1] = byQueue[item.queue]
						end

						table.insert(byQueue[item.queue], produce(c, name))
					end
				end

				parallel(lanes, function()
					print("tick " .. DateTime.GameTime .. ": " .. c .. " produced")
					next_()
				end)
			end)
		end
	end), done)
end

-- Combat ---------------------------------------------------------------------

local LaneCount, LaneWidth = 11, 44

local function clear(x)
	for _, a in ipairs(Map.ActorsInBox(Map.CenterOfCell(CPos.New(x - 12, North - 30)), Map.CenterOfCell(CPos.New(x + 30, North + 30)))) do
		if a.Owner == me or a.Owner == dummy then
			if a.HasProperty("Health") then a.Destroy() end
		end
	end
end

local wet = { ship = true, submarine = true }

local function attack(kind, category, x)
	return function(done)
		local item = Items[kind]
		local distance = item.targets[category]
		local ax, ay, tx, ty
		local aloft = category == "air" or category == "drone"
		local water = wet[category]
		if item.water then
			if water or aloft then
				ay, ty = North - 10, North - 10
			else
				ay, ty = North - 2, North + 1
			end
		elseif water then
			ay, ty = North + 1, North - 2
			-- A unit that stands in the water's reach only from the very shore.
			if item.kind == "aircraft" then ay = North + 10 end
		else
			ay, ty = North + 20, North + 20
		end

		local dx = math.floor(math.sqrt(math.max(1, distance * distance - (ay - ty) * (ay - ty))))
		ax, tx = x, x + dx

		local spec = { vehicle = "mcv", infantry = "e1", building = "powr", ship = "lst", submarine = "ss", air = "ezt.air", drone = "ezt.drone" }
		local target = make(spec[category], dummy, tx, ty)
		if target.HasProperty("Stance") then target.Stance = "HoldFire" end
		local detector = category == "submarine" and make("ezt.detector", me, tx - 2, ty - 6) or nil
		if detector then detector.Stance = "HoldFire" end
		if aloft then
			target.Move(CPos.New(tx + 1, ty))
		end

		local camera = make("camera", me, tx, ty)
		local hit = false
		Trigger.OnDamaged(target, function(_, attacker, damage)
			if attacker.Owner == me and damage > 0 then hit = true end
		end)
		Trigger.OnKilled(target, function(_, attacker)
			if attacker.Owner == me then hit = true end
		end)

		local function finish(shooter, ok)
			if not ok then
				local where = alive(shooter) and (" from " .. shooter.Location.X .. "," .. shooter.Location.Y) or " (shooter gone)"
				report(false, kind .. " does not damage a " .. category .. " target " .. distance .. " cells away" .. where ..
					(target.IsDead and "; target dead" or "; target at " .. target.Location.X .. "," .. target.Location.Y .. " hp " .. target.Health))
			else
				report(true, kind .. " damages a " .. category .. " target")
			end

			remove(camera)
			remove(detector)
			after(60, function()
				clear(x)
				after(10, done)
			end)
		end

		-- A submarine takes a while to dive, an aircraft to take off.
		after(category == "submarine" and 120 or 60, function()
			local shooter = make(kind, me, ax, ay)
			after(item.kind == "building" and 100 or 10, function()
				if not alive(shooter) then return finish(shooter, false) end
				local function order_()
					if alive(shooter) and alive(target) and shooter.HasProperty("Attack") then shooter.Attack(target, true, true) end
				end

				order_()
				after(300, function() if not hit then order_() end end)
				await(function() return hit end, 900, function(ok) finish(shooter, ok) end)
			end)
		end)
	end
end

local function combat(done)
	local lanes = {}
	for i = 1, LaneCount do lanes[i] = {} end
	local n = 0
	for _, name in ipairs(sorted(function(item) return item.targets ~= nil end)) do
		local categories = {}
		for c in pairs(Items[name].targets) do categories[#categories + 1] = c end
		table.sort(categories)
		for _, c in ipairs(categories) do
			if Attacks == "" or string.find(Attacks, name .. ":" .. c, 1, true) then
				local i = n % LaneCount + 1
				table.insert(lanes[i], attack(name, c, 14 + (i - 1) * LaneWidth))
				n = n + 1
			end
		end
	end

	print("tick " .. DateTime.GameTime .. ": " .. n .. " attacks")
	parallel(lanes, done)
end

-- Ammunition: empty it, go home, come back full.
local function rearm(done)
	chain(map(sorted(function(item, name) return item.ammo ~= nil and (Attacks == "" or string.find(Attacks, name .. ":", 1, true) ~= nil) end), function(kind)
		return function(next_)
			local c = Items[kind].countries[1]
			country(c, function()
				order(c, kind, function(unit)
					if not unit then return next_() end
					local ground = Items[kind].targets
					local category = (ground.vehicle and "vehicle") or (ground.building and "building") or "air"
					local spec = { vehicle = "ezt.tank", building = "powr", air = "ezt.air" }
					local x, y = 200, 250
					local target = make(spec[category], dummy, x, y)
					if target.HasProperty("Stance") then target.Stance = "HoldFire" end
					if category == "air" then target.Move(CPos.New(x + 1, y)) end
					local camera = make("camera", me, x, y)
					Trigger.OnKilled(target, function(_, killer)
						print("     tick " .. DateTime.GameTime .. ": " .. kind .. "'s target killed by " .. killer.Type .. " of " .. killer.Owner.InternalName)
					end)
					local function heal()
						if alive(target) then
							target.Health = target.MaxHealth
							after(2, heal)
						end
					end

					heal()
					local function finish()
						remove(camera)
						remove(target)
						remove(unit)
						after(20, next_)
					end

					after(30, function()
						unit.Attack(target, true, true)
						await(function() return unit.IsDead or unit.AmmoCount() == 0 end, 2500, function(empty)
							if not empty or unit.IsDead then
								report(false, kind .. " never empties its ammunition (" .. (unit.IsDead and "dead" or unit.AmmoCount() .. " left at " ..
									unit.Location.X .. "," .. unit.Location.Y .. (unit.IsIdle and ", idle" or ", busy") .. ", target " .. (target.IsDead and "dead" or target.Health)) .. ")")
								return finish()
							end

							remove(target)
							await(function() return unit.IsDead or unit.AmmoCount() == unit.MaximumAmmoCount() end, 4000, function(full)
								report(full and not unit.IsDead, kind .. " goes home and rearms")
								finish()
							end)
						end)
					end)
				end)
			end)
		end
	end), done)
end

-- Transports and houses ------------------------------------------------------

local function carry(kind, passengers, x, done)
	local item = Items[kind]
	local boat = item and item.water
	local y = boat and North or North + 40
	local py = boat and North + 1 or y + 2
	local transport = make(kind, me, x, boat and North - 1 or y)
	if transport.HasProperty("HasPassengers") and transport.HasPassengers then transport.UnloadPassengers() end
	after(150, function()
		-- What came with it gets out first.
		for _, a in ipairs(Map.ActorsInBox(Map.CenterOfCell(CPos.New(x - 6, y - 4)), Map.CenterOfCell(CPos.New(x + 6, y + 8)))) do
			if a.Owner == me and a.Type ~= kind and a.HasProperty("Health") then a.Destroy() end
		end

		local people = {}
		for i, p in ipairs(passengers) do
			people[i] = make(p, me, x - 2 + 2 * i, py)
			people[i].EnterTransport(transport)
		end

		await(function() return transport.PassengerCount == #people end, 600, function(loaded)
			report(loaded, kind .. " loads " .. table.concat(passengers, ", ") .. " (" .. transport.PassengerCount .. "/" .. #people .. ")")
			if transport.HasProperty("Move") then transport.Move(CPos.New(x + 8, boat and North - 1 or y)) end
			after(250, function()
				transport.UnloadPassengers()
				await(function()
					if transport.PassengerCount > 0 then return false end
					for _, a in ipairs(people) do
						if not a.IsDead and not a.IsInWorld then return false end
					end

					return true
				end, 600, function(out)
					local ashore = true
					for _, a in ipairs(people) do
						ashore = ashore and alive(a) and (not boat or a.Location.Y >= North)
					end

					report(loaded and out and ashore, kind .. " unloads them again")
					for _, a in ipairs(people) do remove(a) end
					remove(transport)
					after(20, done)
				end)
			end)
		end)
	end)
end

local function transports(done)
	local jobs = {}
	for i, kind in ipairs(sorted(function(item) return item.cargo ~= nil end)) do
		local passengers = { "e1", "e6" }
		if Items[kind].room == 1 then passengers = { "e3" } end
		if has(Items[kind].cargo, "Vehicle") then passengers = { "e1", "e3", "ezmbt" } end
		jobs[#jobs + 1] = function(next_) carry(kind, passengers, 60 + 30 * i, next_) end
	end

	parallel(map(jobs, function(j) return { j } end), done)
end

local function houses(done)
	local jobs = {}
	for i, kind in ipairs({ "ezhouse", "ezchurch", "ezlighthouse" }) do
		jobs[i] = { function(next_)
			local x, y = 60 + 50 * i, North + 70
			local house = make(kind, Player.GetPlayer("Neutral"), x, y)
			local man, engineer = make("e1", me, x - 3, y + 3), make("e6", me, x - 3, y)
			-- A player takes a house with an engineer before anyone shoots out of it.
			after(10, function() engineer.Capture(house) end)
			await(function() return house.Owner == me end, 900, function(taken)
				report(taken, "an engineer takes " .. kind)
				man.EnterTransport(house)
				await(function() return house.PassengerCount == 1 end, 500, function(in_)
					report(in_, "infantry garrisons " .. kind)
					local enemy = make("e1", dummy, x + 4, y + 1)
					enemy.Stance = "HoldFire"
					local camera = make("camera", me, x + 4, y + 1)
					local hit = false
					Trigger.OnDamaged(enemy, function(_, attacker, damage)
						if damage > 0 then hit = true end
					end)
					await(function() return hit or enemy.IsDead end, 400, function(shot)
						report(shot, "a garrisoned " .. kind .. " shoots" .. (shot and "" or " (" .. house.PassengerCount .. " inside, owner " .. house.Owner.InternalName .. ")"))
						house.UnloadPassengers()
						await(function() return house.PassengerCount == 0 end, 400, function(out)
							report(out, "and lets them out")
							remove(enemy)
							remove(camera)
							remove(man)
							remove(engineer)
							remove(house)
							next_()
						end)
					end)
				end)
			end)
		end }
	end

	parallel(jobs, done)
end

-- Special abilities ----------------------------------------------------------

local function abilities(done)
	local y = North + 100
	local jobs = {}
	local function job(f) jobs[#jobs + 1] = { f } end

	job(function(next_)
		local hurt, medic = make("e1", me, 60, y), make("medi", me, 63, y)
		after(10, function()
			hurt.Health = math.floor(hurt.MaxHealth / 3)
			await(function() return hurt.IsDead or hurt.Health == hurt.MaxHealth end, 600, function(ok)
				report(ok and not hurt.IsDead, "a medic heals")
				remove(hurt)
				remove(medic)
				next_()
			end)
		end)
	end)

	job(function(next_)
		local engineer, prize = make("e6", me, 90, y), make("tent", dummy, 93, y)
		after(100, function()
			engineer.Capture(prize)
			await(function() return prize.IsDead or prize.Owner == me end, 900, function(ok)
				report(ok and not prize.IsDead, "an engineer captures a building")
				remove(prize)
				remove(engineer)
				next_()
			end)
		end)
	end)

	for i, kind in ipairs({ "ezberet", "ezmarine" }) do
		job(function(next_)
			local x = 90 + 40 * i
			local man, prize = make(kind, me, x, y), make("powr", dummy, x + 3, y)
			after(100, function()
				man.Demolish(prize)
				await(function() return prize.IsDead end, 900, function(ok)
					report(ok, kind .. " blows up a building")
					remove(prize)
					remove(man)
					next_()
				end)
			end)
		end)
	end

	job(function(next_)
		me.Cash, me.Resources = 0, 0
		local before = me.Resources + me.Cash
		local harvester = make("harv", me, 134, 238)
		harvester.FindResources()
		await(function() return me.Resources + me.Cash > before end, 2500, function(ok)
			report(ok, "a harvester brings ore to the refinery")
			remove(harvester)
			next_()
		end)
	end)

	job(function(next_)
		local had = #me.GetActorsByType("fact")
		local mcv = make("mcv", me, 230, y)
		after(10, function()
			mcv.Deploy()
			await(function() return #me.GetActorsByType("fact") > had end, 600, function(ok)
				report(ok, "an MCV deploys")
				for _, a in ipairs(me.GetActorsByType("fact")) do a.Destroy() end
				next_()
			end)
		end)
	end)

	parallel(jobs, done)
end

-- Cyber rules that once went wrong -------------------------------------------

local function ghost(owner, action, at)
	make("ezcy.ghost." .. action, owner, at.X, at.Y)
end

local function regressions(done)
	local mine, theirs = ZeroDay.State[me.InternalName], ZeroDay.State[dummy.InternalName]
	local function ready(s)
		s.bandwidth, s.trace, s.lockout, s.lockdown = 200, 0, 0, 0
	end

	local x, y = 330, North + 60

	local function decoys(next_)
		ready(mine)
		local parts = { make("ezcycmd", dummy, x, y + 40), make("ezcyfw", dummy, x + 8, y + 40) }
		for i = 0, 3 do parts[#parts + 1] = make("powr", dummy, x + 12 + 3 * i, y + 40) end
		after(40, function()
			ghost(me, "ransomware", parts[1].Location)
			after(20, function()
				report(mine.lockout > DateTime.GameTime, "a shielded Cyber Centre is a decoy")
				remove(parts[1])
				after(20, function()
					-- The firewall is lost with its centre, and bought again for the next.
					remove(parts[2])
					parts[1], parts[2] = make("ezcycmd", dummy, x, y + 40), make("ezcyfw", dummy, x + 8, y + 40)
					after(40, function()
						ready(mine)
						ghost(me, "ransomware", parts[1].Location)
						after(20, function()
							report(mine.lockout > DateTime.GameTime, "and so is the one built after it")
							for _, a in ipairs(parts) do remove(a) end
							ready(mine)
							next_()
						end)
					end)
				end)
			end)
		end)
	end

	local function captured(next_)
		ready(theirs)
		ready(mine)
		local building = make("apwr", placer, x + 30, y)
		after(20, function()
			ghost(dummy, "ransomware", building.Location)
			after(20, function()
				report(ZeroDay.ransomed(building), "ransomware locks a building")
				building.Owner = me
				after(10, function()
					ghost(me, "lockdown", building.Location)
					after(20, function()
						report(not ZeroDay.ransomed(building), "lockdown clears a building captured after the attack")
						remove(building)
						next_()
					end)
				end)
			end)
		end)
	end

	local function stolenBack(next_)
		ready(theirs)
		ready(mine)
		local drone = make("ezstrike", me, x, y)
		drone.Stance = "HoldFire"
		after(20, function()
			ghost(dummy, "takeover", drone.Location)
			after(30, function()
				report(drone.Owner == dummy, "a drone is stolen")
				ghost(me, "takeover", drone.Location)
				after(30, function()
					report(drone.Owner == me, "and stolen back")
					after(1200, function()
						report(not drone.IsDead and drone.Owner == me, "it survives the end of the takeover")
						remove(drone)
						next_()
					end)
				end)
			end)
		end)
	end

	chain({ decoys, captured, stolenBack }, done)
end

-- A computer player's clicks: buildings and support powers -------------------

local seen, hurt = {}, {}

local function arsenal(done)
	for _, c in ipairs(CountryList) do placer.GrantCondition("ez-country-" .. c) end
	placer.Cash = 1000000
	placer.GrantCondition("placer-go")
	-- Something to aim the powers at, and eyes on it.
	local function targets()
		for i = 0, 5 do
			local at = CPos.New(300 + 4 * (i % 3), 340 + 4 * math.floor(i / 3))
			if #Map.ActorsInBox(Map.CenterOfCell(at), Map.CenterOfCell(CPos.New(at.X + 1, at.Y + 1)), function(a) return a.Owner == dummy end) == 0 then
				local a = make("apwr", dummy, at.X, at.Y)
				Trigger.OnDamaged(a, function(_, attacker) hurt[attacker.Type] = true end)
			end
		end

		after(150, targets)
	end

	targets()
	make("camera", placer, 304, 342)
	local wanted = sorted(function(item, name) return (item.kind == "building") and name ~= "ezcyfw" end)
	local function watch()
		for _, a in ipairs(placer.GetActors()) do seen[a.Type] = true end
		after(3, watch)
	end

	watch()
	local placed = {}
	await(function()
		for _, name in ipairs(wanted) do
			if seen[name] then placed[name] = true end
		end

		for _, name in ipairs(wanted) do
			if not placed[name] then return false end
		end

		return true
	end, 4000, function()
		for _, name in ipairs(wanted) do
			report(placed[name], "a player can place " .. name)
		end

		after(2500, function()
			local function need(what, ok) report(ok, "support power: " .. what) end
			for _, order_ in ipairs(PowerOrders) do
				local actors = ({ EzScan = "camera", EzElite = "e1r1", EzLanding = "ezlanding", EzMobilise = "ezmobilise", EzSurge = "ezsurge",
					EzPatrol = "ezpatrol", EzBlackout = "ezblackout", EzAirlift = "e1", EzPrecision = "ezhvcruise", EzGunrun = "ezflyby",
					EzhvHydrogenStrike = "ezhbombmark" })[order_]
				if actors then need(order_ .. " brings " .. actors, seen[actors] ~= nil) end
			end

			local attackers = {}
			for k in pairs(hurt) do attackers[#attackers + 1] = k end
			table.sort(attackers)
			print("     damage to the targets came from: " .. table.concat(attackers, " "))
			for _, k in ipairs({ "ezflyby", "ezhvcruise", "ezraid" }) do need(k .. " does damage", hurt[k] == true) end
			done()
		end)
	end)
end

WorldLoaded = function()
	gameLoaded()
	me = Player.GetPlayer("Multi0")
	dummy = Player.GetPlayer("Dummy")
	placer = Player.GetPlayer("Placer")
	Trigger.OnAnyProduction(function(producer, produced)
		if produced.Owner == me then born[produced.Type] = { produced, producer } end
	end)
	after(5, function()
		base()
		local phases = { { "production", production }, { "combat", combat }, { "rearm", rearm }, { "transports", transports },
			{ "houses", houses }, { "abilities", abilities }, { "regressions", regressions },
			{ "arsenal", arsenal } }
		local jobs = {}
		for _, phase in ipairs(phases) do
			if Only == "" or string.find(Only, phase[1], 1, true) then
				jobs[#jobs + 1] = function(next_)
					print("== " .. phase[1] .. " at tick " .. DateTime.GameTime)
					phase[2](next_)
				end
			end
		end

		-- The computer player needs no one else's turn.
		after(100, function()
			chain(jobs, function()
				print("PROBE DONE at tick " .. DateTime.GameTime)
			end)
		end)
	end)
end

Tick = gameTick
