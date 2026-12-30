execute store result storage boomcity:pop arg.i int 1 run scoreboard players get #p bc
execute if score #done bc matches 0 run function boomcity:zz/try_slot with storage boomcity:pop arg
scoreboard players add #p bc 1
scoreboard players operation #p bc %= #6 bc
