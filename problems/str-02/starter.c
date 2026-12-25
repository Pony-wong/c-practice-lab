#include <stdio.h>

int my_len(const char *s) {
    // 在这里写，不要用 strlen
    return 0;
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
