#include <stdio.h>

int main(void) {
    int a[] = {10, 20, 30, 40};
    int *p = a + 1;
    printf("%d %d %d\n", *p, *(p + 2), (int)(p - a));
    p++;
    printf("%d\n", p[-1] + *p);
    return 0;
}
