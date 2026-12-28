-- Ocean crossings for tools/ocean-test.py. West land is x < 30, east land x >= 90, water between.
Failed = 0

function Report(ok, text)
	if not ok then Failed = Failed + 1 end
	print("OCEAN " .. (ok and "PASS " or "FAIL ") .. text)
end

function Make(kind, owner, x, y, facing)
	return Actor.Create(kind, true, { Owner = owner, Location = CPos.New(x, y), Facing = facing or Angle.East })
end

function East(actor) return not actor.IsDead and actor.IsInWorld and actor.Location.X >= 90 end

-- Runs next as soon as test() holds, or reports a failure after limit ticks.
function Await(limit, what, test, next)
	local start = DateTime.GameTime
	local function look()
		if test() then
			Report(true, what .. " (" .. DateTime.GameTime - start .. " ticks)")
			next()
		elseif DateTime.GameTime - start > limit then
			Report(false, what .. ": not within " .. limit .. " ticks")
			next()
		else
			Trigger.AfterDelay(5, look)
		end
	end
	look()
end

function All(list, test)
	for _, a in ipairs(list) do if not test(a) then return false end end
	return true
end

function Yards() return #Me.GetActorsByType("fact") end

function BuildThem(next)
	Me.Cash = 20000
	Report(Me.HasPrerequisites({ "ez-oceans" }) == Oceans, "the map switch is " .. (Oceans and "on" or "off"))
	-- Build says yes even when the queue refuses the order, so only what is delivered counts.
	Me.Build({ "lst" }, function(units) Lst = units[1] end)
	Me.Build({ "ezchinook" }, function(units) Chinook = units[1] end)
	Await(3000, "the naval yard delivers a landing craft", function() return Lst end, function()
		if Oceans then return Await(3000, "the airfield delivers a Chinook", function() return Chinook end, next) end
		Trigger.AfterDelay(1500, function()
			Report(not Chinook and #Me.GetActorsByType("ezchinook") == 0, "the airfield delivers no Chinook")
			next()
		end)
	end)
end

function BySea(next)
	local load = { Make("mcv", Me, 26, 12), Make("e6", Me, 26, 14), Make("ezmbt", Me, 26, 16), Make("jeep", Me, 26, 10),
		Make("harv", Me, 26, 8) }
	Lst.Move(CPos.New(30, 12))
	Trigger.OnIdle(Lst, function()
		Trigger.Clear(Lst, "OnIdle")
		for _, a in ipairs(load) do a.EnterTransport(Lst) end
	end)
	Await(1500, "landing craft loads an MCV, engineer, tank, jeep and harvester", function() return Lst.PassengerCount == 5 end, function()
		Lst.Move(CPos.New(89, 12))
		Lst.UnloadPassengers()
		Await(1500, "landing craft lands all five overseas", function() return All(load, East) end, function()
			local yards = Yards()
			load[1].Move(CPos.New(100, 12))
			load[1].Deploy()
			Await(800, "the shipped MCV founds a base", function() return Yards() > yards end, next)
		end)
	end)
end

function Squad(next)
	local squad = {}
	for i = 1, 13 do squad[i] = Make(i == 1 and "e6" or "e1", Me, 18 + i % 5, 26 + math.floor(i / 5)) end
	Chinook.Move(CPos.New(20, 24))
	Trigger.OnIdle(Chinook, function()
		Trigger.Clear(Chinook, "OnIdle")
		for _, a in ipairs(squad) do a.EnterTransport(Chinook) end
	end)
	Await(1500, "Chinook boards twelve infantry", function() return Chinook.PassengerCount == 12 end, function()
		-- With soldiers inside, the hook stays up.
		local jeep = Make("jeep", Me, 24, 24)
		Chinook.PickupCarryable(jeep)
		Trigger.AfterDelay(150, function()
			Report(jeep.IsInWorld and Chinook.PassengerCount == 12, "no thirteenth soldier and no vehicle on top of a squad")
			jeep.Destroy()
			Chinook.UnloadPassengers(CPos.New(98, 26))
			local function landed()
				local n = 0
				for _, a in ipairs(squad) do if East(a) then n = n + 1 end end
				return n == 12
			end
			Await(2000, "Chinook lands the squad overseas", landed, next)
		end)
	end)
end

function Hook(cargo, what, next)
	Chinook.PickupCarryable(cargo)
	-- A new actor joins the world at the end of the tick; before that it looks like one on the hook.
	Trigger.AfterDelay(5, function()
		Report(cargo.IsInWorld, what .. " waits on the ground")
		Await(2500, "Chinook hooks " .. what, function() return not cargo.IsInWorld and not cargo.IsDead end, next)
	end)
end

function Lift(kind, y, next)
	local cargo = Make(kind, Me, 20, y)
	Hook(cargo, kind, function()
		Chinook.DeliverCarryable(CPos.New(100, y))
		Await(2500, "Chinook sets " .. kind .. " down overseas", function() return East(cargo) end, function() next(cargo) end)
	end)
end

function ByAir(next)
	Lift("jeep", 32, function()
		Lift("ezmbt", 36, function()
			Lift("mcv", 42, function(mcv)
				local yards = Yards()
				mcv.Deploy()
				Await(500, "the flown MCV founds a base", function() return Yards() > yards end, next)
			end)
		end)
	end)
end

-- A defended shore stops a lone transport, by air and by sea.
function Defended(next)
	for i = 0, 3 do Make("powr", Blue, 108, 70 + 4 * i) end
	Make("sam", Blue, 94, 78)
	Make("sam", Blue, 94, 82)
	local mcv, flown = Make("mcv", Me, 20, 80), Chinook
	Hook(mcv, "an MCV for the raid", function()
		flown.DeliverCarryable(CPos.New(100, 80))
		Await(2500, "two SAM sites down the Chinook and its load", function() return flown.IsDead and mcv.IsDead end, function()
			Trigger.AfterDelay(100, function()
				Report(#Me.GetActorsByType("ezchinook.husk") == 0, "no wreck is left hanging")
				local craft, crew = Make("lst", Me, 30, 60), Make("e1", Me, 28, 60)
				crew.EnterTransport(craft)
				Await(500, "landing craft loads again", function() return craft.PassengerCount == 1 end, function()
					Make("dd", Blue, 62, 57)
					Make("dd", Blue, 62, 63)
					craft.Move(CPos.New(89, 60))
					Await(1500, "two destroyers sink the landing craft and its load", function() return craft.IsDead and crew.IsDead end, next)
				end)
			end)
		end)
	end)
end

function Done() print("OCEAN DONE " .. Failed) end

WorldLoaded = function()
	Me, Blue = Player.GetPlayer("Multi0"), Player.GetPlayer("Blue")
	-- Prerequisites settle once the placed buildings are up.
	Trigger.AfterDelay(50, function()
		BuildThem(function()
			if not Oceans then return Done() end
			BySea(function() Squad(function() ByAir(function() Defended(Done) end) end) end)
		end)
	end)
end
