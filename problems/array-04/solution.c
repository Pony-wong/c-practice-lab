#include <stdio.h>

int main(void) {
    int a[5] = {3, 1};
    printf("%d\n", a[1] + a[4]);
    printf("%d\n", (int)(sizeof(a) / sizeof(a[0])));
    return 0;
}
