scoreboard players set #done bc 1
scoreboard players set #gap bc 3
$scoreboard players set #t$(i) bc 0
$data modify storage boomcity:pop p$(i) set value {i:$(i),k:"s",r:1,undo:""}
execute store result score #x bc run random value 0..9
$execute if score #x bc matches 5..7 run data modify storage boomcity:pop p$(i).k set value "m"
$execute if score #x bc matches 8..9 run data modify storage boomcity:pop p$(i).k set value "l"
$execute store result storage boomcity:pop p$(i).r int 1 run random value 0..2
$execute if score #p bc matches 1..4 store result storage boomcity:pop p$(i).r int 1 run random value 1..2
$execute store result storage boomcity:pop p$(i).amount int 1 run scoreboard players get #pend bc
scoreboard players operation #a bc = #pend bc
scoreboard players set #pend bc 0
$function boomcity:zz/undo {i:$(i)}
$scoreboard players set #x bc $(i)
$function boomcity:zz/pos {i:$(i)}
execute as @a at @s run playsound boomcity:coin master @s ~ ~ ~ 0.4 1
