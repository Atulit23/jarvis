jarvis() {
    json_output=$(python3 /home/atulitgaur/jarvis/jarvis.py "$@")

    type=$(echo "$json_output" | jq -r '.type')
    confirmation=$(echo "$json_output" | jq -r '.confirmation_text // empty')

    # Extract content as proper JSON array
    mapfile -t commands < <(echo "$json_output" | jq -r '.content[] // empty')

    if [[ "$type" == "command_exec" ]]; then

        for cmd in "${commands[@]}"; do

            if [[ "$cmd" == __CD__* ]]; then
                dir="${cmd#__CD__ }"
                cd "$dir"

            elif [[ "$cmd" == __SOURCE__* ]]; then
                file="${cmd#__SOURCE__ }"
                source "$file"

            else
                # Capture both stdout & stderr
                cmd_output=$(bash -c "$cmd" 2>&1)
                echo "__OUT__:$cmd_output"
            fi
        done

        echo "$confirmation"

    else
        content=$(echo "$json_output" | jq -r '.content')
        echo
        printf "%s\n" "$content" | fmt -w 80
        echo
    fi
}
