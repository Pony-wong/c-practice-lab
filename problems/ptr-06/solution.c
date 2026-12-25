#include <stdio.h>

char *find(char *s, char c) {
    while (*s != '\0') {
        if (*s == c) {
            return s;
        }
        s++;
    }
    return NULL;
}

int main(void) {
    char s[51], c;
    scanf("%50s %c", s, &c);
    char *p = find(s, c);
    if (p == NULL) {
        printf("none\n");
    } else {
        printf("%s\n", p);
    }
    return 0;
}
