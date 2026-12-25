#include <stdio.h>

int main(void) {
    int a = 5, b = 8;
    int *p = &a;
    *p = 10;
    p = &b;
    *p = *p + 1;
    printf("%d %d\n", a, b);
    return 0;
}
