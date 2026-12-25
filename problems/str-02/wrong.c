#include <stdio.h>

int my_len(const char *s) {
    int n = 0;
    while (s[n] != '\0') {
        n++;
    }
    return n + 1;
}

int main(void) {
    char a[51], b[51];
    scanf("%50s %50s", a, b);
    if (my_len(b) > my_len(a)) {
        printf("%s %d\n", b, my_len(b));
    } else {
        printf("%s %d\n", a, my_len(a));
    }
    return 0;
}
