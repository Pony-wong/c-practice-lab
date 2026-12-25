#include <stdio.h>

int main(void) {
    char c = 'a';
    c = c + 2;
    int n = '7' - '0';
    printf("%c %d\n", c, n + 1);
    printf("%c\n", 'A' + n);
    return 0;
}
