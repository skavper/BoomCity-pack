# Usage: /function boomcity:jackpot {amount:5000}
$data modify storage boomcity:pop p8 set value {i:8,k:"big",r:0,L:"",R:"",undo:"",amount:$(amount)}
$scoreboard players set #a bc $(amount)
function boomcity:zz/undo {i:8}
scoreboard players set #t8 bc 0
execute as @a at @s run playsound boomcity:jackpot master @s ~ ~ ~ 0.6 1
