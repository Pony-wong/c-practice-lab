#include <stdio.h>

int to_number(const char *s) {
    int n = 0, i = 0;
    if (s[0] == '-') {
        i = 1;
    }
    while (s[i] != '\0') {
        n = n * 10 + (s[i] - '0');
        i++;
    }
    if (s[0] == '-') {
        n = -n;
    }
    return n;
}

int main(void) {
    char s[21];
    scanf("%20s", s);
    printf("%d\n", to_number(s) + 1);
    return 0;
}
