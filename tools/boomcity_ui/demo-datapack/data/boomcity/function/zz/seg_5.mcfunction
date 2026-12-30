execute if score #t5 bc matches 22.. run return run function boomcity:zz/end {i:5}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p5.t int 1 run scoreboard players get #t5 bc
function boomcity:zz/text with storage boomcity:pop p5
scoreboard players add #t5 bc 1
