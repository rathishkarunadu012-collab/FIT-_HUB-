function bmi() {

    let weight = document.getElementById("weight").value
    let height = document.getElementById("height").value / 100

    let result = weight / (height * height)

    let msg = ""

    if (result < 18.5)
        msg = "Underweight"

    else if (result < 25)
        msg = "Healthy"

    else if (result < 30)
        msg = "Overweight"

    else
        msg = "Obese"

    document.getElementById("result").innerHTML =
        "BMI: " + result.toFixed(2) + " (" + msg + ")"

}