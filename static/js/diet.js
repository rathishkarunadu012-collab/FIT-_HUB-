function diet(){

let weight=document.getElementById("weight").value

let plan=""

if(weight<60)
plan="High protein diet: eggs, milk, chicken"

else if(weight<80)
plan="Balanced diet: rice, vegetables, protein"

else
plan="Low carb diet: vegetables and lean meat"

document.getElementById("diet").innerHTML=plan
}