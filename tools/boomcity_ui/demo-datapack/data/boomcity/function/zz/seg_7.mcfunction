execute if score #t7 bc matches 20.. run return run function boomcity:zz/end {i:7}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p7.t int 1 run scoreboard players get #t7 bc
function boomcity:zz/coin_text with storage boomcity:pop p7
scoreboard players add #t7 bc 1
