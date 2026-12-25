"""Explanations of the newer problems, with the logic a faithful reader would record.

None marks a step the student did not specify. Mistakes are deliberate and must be kept.
"""

EXPLANATIONS: dict[str, tuple[str, str, dict[str, str | None]]] = {
    "a value given in words before the loop": (
        "linear-search",
        "Pos ni minus one ga pettukunta. Index zero nunchi last element varaku chusta. Element "
        "target ki equal aithe, pos lo aa index pettukoni loop aapestha. Chivariki pos print chesta.",
        {"comparison": "a[i]==target", "update": "pos=i", "after_match": "stop", "not_found": "pos=-1"},
    ),
    "a wrong value given in words before the loop": (
        "linear-search",
        "Pos starts at zero. I look at every element from the first to the last. If the element "
        "equals the target, I put its index in pos and stop. At the end I print pos.",
        {"comparison": "a[i]==target", "update": "pos=i", "after_match": "stop", "not_found": "pos=0"},
    ),
    "linear, telugu english": (
        "linear-search",
        "Index 0 nundi i < n varaku prathi element ni target tho compare chestanu. a[i] target ki "
        "equal ayithe aa index print chesi akkade aagipothanu. Loop motham ayipoyaka dorakakapothe "
        "-1 print chestanu.",
        {"loop_start": "i=0", "loop_end_condition": "i<n", "comparison": "a[i]==target",
         "update": "print(i)", "after_match": "stop", "not_found": "print(-1)"},
    ),
    "linear, wrong and incomplete": (
        "linear-search",
        "I go through the array from index 1 while i is less than n. If the element is equal to the "
        "target I print the element.",
        {"loop_start": "i=1", "loop_end_condition": "i<n", "comparison": "a[i]==target",
         "update": "print(a[i])", "after_match": None, "not_found": None},
    ),
    "linear, goes on": (
        "linear-search",
        "pos starts as -1. I check every element, and whenever a[i] == target I store i in pos and "
        "continue with the next element until the end. Then I print pos.",
        {"loop_start": "i=0", "loop_end_condition": "i<n", "comparison": "a[i]==target",
         "update": "pos=i", "after_match": "continue", "not_found": "pos=-1"},
    ),
    "second, telugu english": (
        "second-largest",
        "max ni a[0] tho start chestanu, second ni smallest possible number tho start chestanu. "
        "Index 1 nundi i < n varaku velli, a[i] max kanna pedda ga unte mundu second lo max petti, "
        "tarvata max lo a[i] pedathanu. Lekapothe a[i] second kanna pedda ga undi max ki equal "
        "kakapothe second = a[i] chestanu. Chivariki second print chestanu. Second value lekapothe "
        "-1 print chestanu.",
        {"initialisation": "max=a[0]", "second_start": "second=INT_MIN", "loop_start": "i=1",
         "loop_end_condition": "i<n", "comparison": "a[i]>max", "update": "second=max,max=a[i]",
         "second_comparison": "a[i]>second&&a[i]!=max", "second_update": "second=a[i]",
         "output": "print(second)", "not_found": "print(-1)"},
    ),
    "second, wrong and incomplete": (
        "second-largest",
        "max and second both start at 0. I visit every element. If a[i] is greater than max, max "
        "becomes a[i]. Otherwise if a[i] is greater than second, second becomes a[i]. At the end I "
        "print second.",
        {"initialisation": "max=0", "second_start": "second=0", "loop_start": "i=0",
         "loop_end_condition": "i<n", "comparison": "a[i]>max", "update": "max=a[i]",
         "second_comparison": "a[i]>second", "second_update": "second=a[i]",
         "output": "print(second)", "not_found": None},
    ),
    "binary, telugu english": (
        "binary-search",
        "low ni 0 ga, high ni n-1 ga pettukuntanu. low <= high unnantha varaku loop chestanu. mid = "
        "(low + high) / 2. a[mid] target ki equal ayithe mid print chesi aagipothanu. a[mid] target "
        "kanna chinna ga unte low = mid + 1 chestanu, lekapothe high = mid - 1 chestanu. Dorakakapothe "
        "loop tarvata -1 print chestanu.",
        {"low_start": "low=0", "high_start": "high=n-1", "loop_end_condition": "low<=high",
         "middle": "mid=(low+high)/2", "comparison": "a[mid]==target", "update": "print(mid)",
         "direction": "a[mid]<target", "direction_true": "low=mid+1",
         "direction_false": "high=mid-1", "not_found": "print(-1)"},
    ),
    "binary, halves without bounds": (
        "binary-search",
        "low is 0 and high is n - 1. While low is less than high, take the middle of low and high. If "
        "a[mid] equals the target, print mid. If the target is greater than a[mid], search the right "
        "half, otherwise search the left half. Print -1 after the loop if it was not found.",
        {"low_start": "low=0", "high_start": "high=n-1", "loop_end_condition": "low<high",
         "middle": "mid=(low+high)/2", "comparison": "a[mid]==target", "update": "print(mid)",
         "direction": "target>a[mid]", "direction_true": None, "direction_false": None,
         "not_found": "print(-1)"},
    ),
    "binary, keeps mid": (
        "binary-search",
        "Start with low = 0 and high = n. Repeat while low < high. mid is (low + high) / 2. "
        "If a[mid] is the target, return mid. If a[mid] is smaller than the target set low to mid, "
        "else set high to mid. If it is never found return -1.",
        {"low_start": "low=0", "high_start": "high=n", "loop_end_condition": "low<high",
         "middle": "mid=(low+high)/2", "comparison": "a[mid]==target", "update": "print(mid)",
         "direction": "a[mid]<target", "direction_true": "low=mid", "direction_false": "high=mid",
         "not_found": "print(-1)"},
    ),
    "bubble, telugu english": (
        "bubble-sort",
        "Outer loop i = 0 nundi i < n-1 varaku. Inner loop j = 0 nundi j < n-i-1 varaku. a[j] a[j+1] "
        "kanna pedda ga unte rendu swap chestanu. Chivariki array motham print chestanu.",
        {"outer_start": "i=0", "outer_condition": "i<n-1", "inner_start": "j=0",
         "inner_condition": "j<n-i-1", "comparison": "a[j]>a[j+1]", "update": "swap(a[j],a[j+1])",
         "early_stop": None, "output": "print(a)"},
    ),
    "bubble, wrong and early": (
        "bubble-sort",
        "The outer loop runs i from 0 while i < n. The inner loop runs j from 0 while j < n. If a[j] is "
        "smaller than a[j+1] I swap them. If no swap happened in a round I stop. Then I print the array.",
        {"outer_start": "i=0", "outer_condition": "i<n", "inner_start": "j=0",
         "inner_condition": "j<n", "comparison": "a[j]<a[j+1]", "update": "swap(a[j],a[j+1])",
         "early_stop": "stop", "output": "print(a)"},
    ),
    "bubble, vague": (
        "bubble-sort",
        "Pakka pakka elements ni compare chesi swap chestanu, array sort ayyevaraku. Tarvata print "
        "chestanu.",
        {"outer_start": None, "outer_condition": None, "inner_start": None, "inner_condition": None,
         "comparison": None},
    ),
    # The five problems added with the configured engine. Not yet run against Sarvam.
    "smallest, telugu english": (
        "smallest-element",
        "min ni a[0] tho start chestanu. Index 1 nundi i < n varaku velli, a[i] min kanna chinna ga "
        "unte min = a[i] chestanu. Chivariki min print chestanu.",
        {"initialisation": "min=a[0]", "loop_start": "i=1", "loop_end_condition": "i<n",
         "comparison": "a[i]<min", "update": "min=a[i]", "output": "print(min)"},
    ),
    "smallest, wrong start": (
        "smallest-element",
        "I start min at 0 and visit every element. If a[i] is smaller than min, min becomes a[i]. "
        "At the end I print min.",
        {"initialisation": "min=0", "loop_start": "i=0", "loop_end_condition": "i<n",
         "comparison": "a[i]<min", "update": "min=a[i]", "output": "print(min)"},
    ),
    "sum, telugu english": (
        "sum-of-array",
        "sum ni 0 tho start chestanu. Index 0 nundi i < n varaku velli, prathi sari sum ki a[i] add "
        "chestanu. Chivariki sum print chestanu.",
        {"initialisation": "sum=0", "loop_start": "i=0", "loop_end_condition": "i<n",
         "comparison": None, "update": "sum=sum+a[i]", "output": "print(sum)"},
    ),
    "sum, replaces and skips": (
        "sum-of-array",
        "Sum starts at 0. The loop goes from index 1 while i is less than n, and each time I put a[i] "
        "in sum. Then I print sum.",
        {"initialisation": "sum=0", "loop_start": "i=1", "loop_end_condition": "i<n",
         "comparison": None, "update": "sum=a[i]", "output": "print(sum)"},
    ),
    "even, english": (
        "count-even",
        "count is 0 at first. I go through every element. If a[i] % 2 is equal to 0, I increase count "
        "by 1. After the loop I print count.",
        {"initialisation": "count=0", "loop_start": "i=0", "loop_end_condition": "i<n",
         "comparison": "a[i]%2==0", "update": "count=count+1", "output": "print(count)"},
    ),
    "even, does not say how": (
        "count-even",
        "Anni elements chusi, even numbers ni count chesi, chivariki count print chestanu.",
        {"initialisation": None, "comparison": None, "output": "print(count)"},
    ),
    "occurrences, telugu english": (
        "count-occurrences",
        "count = 0 tho start chestanu. Index 0 nundi i < n varaku velli, a[i] target ki equal ayithe "
        "count ni okati penchutanu. Loop ayyaka count print chestanu.",
        {"initialisation": "count=0", "loop_start": "i=0", "loop_end_condition": "i<n",
         "comparison": "a[i]==target", "update": "count=count+1", "output": "print(count)"},
    ),
    "occurrences, keeps the position": (
        "count-occurrences",
        "count starts at 0. For i from 0 while i < n - 1, if a[i] equals the target I set count to i. "
        "At the end I print count.",
        {"initialisation": "count=0", "loop_start": "i=0", "loop_end_condition": "i<n-1",
         "comparison": "a[i]==target", "update": "count=i", "output": "print(count)"},
    ),
    "last, goes on": (
        "last-occurrence",
        "pos starts as -1. I check every element from index 0, and whenever a[i] == target I store i "
        "in pos and continue until the end. Then I print pos.",
        {"loop_start": "i=0", "loop_end_condition": "i<n", "comparison": "a[i]==target",
         "update": "pos=i", "after_match": "continue", "not_found": "pos=-1"},
    ),
    "last, from the right": (
        "last-occurrence",
        "Chivari index n - 1 nundi i >= 0 varaku venakki velthanu. a[i] target ki equal ayithe i print "
        "chesi aagipothanu. Dorakakapothe loop tarvata -1 print chestanu.",
        {"loop_start": "i=n-1", "loop_end_condition": "i>=0", "comparison": "a[i]==target",
         "update": "print(i)", "after_match": "stop", "not_found": "print(-1)"},
    ),
}  # fmt: skip

_SAME = {
    "i<=n-1": "i<n", "target==a[mid]": "a[mid]==target", "target==a[i]": "a[i]==target",
    "low+(high-low)/2": "(low+high)/2", "max<a[i]": "a[i]>max", "a[mid]>target": "target<a[mid]",
    "target>a[mid]": "a[mid]<target", "i<=n-2": "i<n-1", "j<=n-i-2": "j<n-i-1", "j<n-1-i": "j<n-i-1",
    "a[i]!=max&&a[i]>second": "a[i]>second&&a[i]!=max", "swap(a[j+1],a[j])": "swap(a[j],a[j+1])",
}  # fmt: skip


def same_form(expression: str | None) -> str | None:
    if expression is None:
        return None
    text = "".join(expression.split()).rstrip(";").replace("(a[i]>second)&&(a[i]!=max)", "a[i]>second&&a[i]!=max")
    if text.startswith("return") and not text.startswith("return("):
        text = f"print({text[6:]})"
    text = text.replace("return(", "print(")
    # "return mid" and "pos = mid" both give mid as the answer.
    if text.startswith("pos="):
        text = f"print({text[4:]})"
    return _SAME.get(text, text)


def wrong_steps(logic, expected: dict[str, str | None]) -> list[str]:
    return [
        f"{name}: expected {want!r}, got {got!r}"
        for name, want in expected.items()
        if (got := same_form(getattr(logic, name).expression)) != same_form(want)
    ]
