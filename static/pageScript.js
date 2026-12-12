function loadPage() {
    fetch("/data")
        .then(response => response.json())
        .then(json => {
            createDropdown("audio_files", "audio_file", "audioFileSelect", json);
            createDropdown("links", "link", "linkSelect", json);

            setValue("min_value", "minValue", json);
            setValue("max_value", "maxValue", json);

            setBool("loop", "loop", json);
            setBool("normalize_volume", "normalize", json);

        })
}

function createDropdown(usedList, usedSetting, id, file){
    let selectedOption = file.settings[usedSetting];
    let list = file[usedList];
    let code = "";

    for(let i in list){
        let option = list[i];

        if(selectedOption === option)
        {
            code += ('<option value=' + option + ' selected>' + option + '</option>');
        }
        else code += ('<option value=' + option + '>' + option + '</option>');
    }

    document.getElementById(id).innerHTML = code;
}

function setValue(usedSetting, id, file){
    let value = file.settings[usedSetting];

    document.getElementById(id).innerHTML = value;
}

function setBool(usedSetting, id, file){
    let bool = file.settings[usedSetting];

    if(bool){
        document.getElementById(id).style.backgroundColor="green";
    }
    else document.getElementById(id).style.backgroundColor="red";
}

loadPage();