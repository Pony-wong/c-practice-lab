#include <stdio.h>

int main(void) {
    char s[202];
    int count = 0;
    char before = ' ';
    fgets(s, sizeof(s), stdin);
    for (int i = 0; s[i] != '\0' && s[i] != '\n'; i++) {
        if (before == ' ' && s[i] != ' ') {
            count++;
        }
        before = s[i];
    }
    printf("%d\n", count);
    return 0;
}
