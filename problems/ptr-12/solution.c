#include <stdio.h>

void change(int a[], int n) {
    a[0] = 9;
    a = a + 1;
    a[0] = 8;
    n = 0;
}

int main(void) {
    int b[3] = {1, 2, 3};
    int n = 3;
    change(b, n);
    printf("%d %d %d\n", b[0], b[1], b[2]);
    printf("%d\n", n);
    return 0;
}
