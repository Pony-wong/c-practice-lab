#include <stdio.h>

void rotate(int *a, int *b, int *c) {
    int t = *c;
    *c = *b;
    *b = *a;
    *a = t;
}

int main(void) {
    int a, b, c;
    scanf("%d %d %d", &a, &b, &c);
    rotate(&a, &b, &c);
    printf("%d %d %d\n", a, b, c);
    return 0;
}
